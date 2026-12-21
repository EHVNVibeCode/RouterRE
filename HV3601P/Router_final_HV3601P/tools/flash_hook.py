#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
flash_hook.py -- vá rootfs (chèn hook boot) cho HV3601P V9.2 trên router mới.

Nguyên lý: CRC-neutral in-place patch.
  - Tự nhận diện bank đang boot (A: 0x700000 / B: 0x2500000).
  - Kiểm tra version header + CRC toàn rootfs + block 129 gốc.
  - Ghi DUY NHẤT block 129 (128 KB) qua /dev/mtd0 + MEMERASE.
  - KHÔNG ghi header.
  - Chép nguyên cây /usercfg (boot.sh + features/*) lên phân vùng rw mtd4.

Mặc định chỉ KIỂM TRA (dry-run). Thêm --go để thực sự ghi flash.

Ví dụ:
  python flash_hook.py --host 192.168.22.253
  python flash_hook.py --host 192.168.22.253 --go
  python flash_hook.py --host 192.168.22.253 --go --reboot
  python flash_hook.py --host 192.168.22.253 --restore --go
"""
import argparse
import hashlib
import os
import re
import socket
import struct
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from tnclient import login                      # noqa: E402
from make_mtd_writer import build               # noqa: E402
from push_usercfg import push_tree, TMP_HEX     # noqa: E402

PAYLOAD_DIR = os.path.join(ROOT, 'payload')
BLK = 0x20000
ROOTFS_SIZE = 0x1040000

BANKS = {
    0x700000: dict(name='A', rootfs=0xA60000, blk129=0x1A80000, hdr=0x1AA0000),
    0x2500000: dict(name='B', rootfs=0x2860000, blk129=0x3880000, hdr=0x38A0000),
}

EXPECT_VERSION = b'V9.2.0P4_VN1'
EXPECT_ROOTFS_CRC = 0x5B3F945D


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_payload(name):
    with open(os.path.join(PAYLOAD_DIR, name), 'rb') as f:
        return f.read()


# --------------------------------------------------------------------------
# telnet helpers
# --------------------------------------------------------------------------
def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def parse_hex(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''


def read_bytes(t, dev, off, n, total=900):
    return parse_hex(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                           % (off, n, dev), total=total))


def push_batched(t, data, remote, chunk=400, batch=8, total=240):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    nb = (len(pieces) + batch - 1) // batch
    for b in range(0, len(pieces), batch):
        lines = []
        for j, p in enumerate(pieces[b:b + batch]):
            idx = b + j
            esc = ''.join('\\%03o' % x for x in p)
            redir = '>' if idx == 0 else '>>'
            lines.append("printf '" + esc + "' " + redir + " " + remote)
        mk = '__B%d__' % b
        lines.append("echo __B''%d__" % b)
        t.send('\n'.join(lines) + '\n')
        r = t.read_until([mk.encode()], idle=0.8, total=total)
        if mk.encode() not in r:
            raise RuntimeError('push batch %d/%d that bai' % (b // batch + 1, nb))
        print('    batch %d/%d' % (b // batch + 1, nb), flush=True)


def wait_port(host, port=23, timeout=360):
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(3)
        try:
            s = socket.create_connection((host, port), timeout=2)
            s.close()
            return time.time() - t0
        except Exception:
            pass
    return None


# --------------------------------------------------------------------------
# detect bank
# --------------------------------------------------------------------------
def detect_bank(t):
    r = txt(run_m(t, 'cat /proc/zte/verinfo/versionstates'))
    m = re.search(r'currentverphyaddr:\s*0x([0-9a-fA-F]+)', r)
    if m:
        return int(m.group(1), 16), 'versionstates'
    r = txt(run_m(t, 'cat /proc/cmdline'))
    for base in sorted(BANKS, reverse=True):
        if ('0x%x' % base) in r.lower():
            return base, 'cmdline'
    return None, None


# --------------------------------------------------------------------------
# write one erase block
# --------------------------------------------------------------------------
def write_block(t, payload, off, label):
    elf, _ = build(payload, off, '/dev/mtd0', do_erase=True,
                   erase_len=BLK, do_write=True)
    remote = '/tmp/fh_%s' % label
    print('  push %s (%d bytes)' % (label, len(elf)), flush=True)
    push_batched(t, elf, remote)
    back = read_bytes(t, remote, 0, len(elf))
    print('    pullback match=%s sha=%s' % (back == elf, sha(back)[:16]), flush=True)
    if back != elf:
        raise SystemExit('PULLBACK MISMATCH (%s) -- dung lai' % label)

    r = run_m(t, 'chmod 755 %s; sync; %s; echo WRET=$?; sync' % (remote, remote), 900)
    out = txt(r)
    m = re.search(r'WRET=(\d+)', out)
    print('    exec: %s' % out.strip().replace('\n', ' '), flush=True)
    if not m or m.group(1) != '0':
        raise SystemExit('GHI THAT BAI (%s) -- dung lai' % label)

    got = read_bytes(t, '/dev/mtd0', off, BLK)
    ok = (got == payload)
    print('    readback match=%s sha=%s' % (ok, sha(got)[:16]), flush=True)
    if not ok:
        raise SystemExit('VERIFY FAILED (%s) -- dung lai' % label)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='192.168.22.253')
    ap.add_argument('--user', default='admin')
    ap.add_argument('--pw', default='admin')
    ap.add_argument('--port', type=int, default=23)
    ap.add_argument('--go', action='store_true', help='thuc su ghi flash')
    ap.add_argument('--reboot', action='store_true', help='reboot va kiem tra sau khi ghi')
    ap.add_argument('--restore', action='store_true', help='khoi phuc block 129 goc')
    ap.add_argument('--no-bootsh', dest='no_bootsh', action='store_true',
                    help='khong chep cay /usercfg')
    ap.add_argument('--check-fallback', action='store_true',
                    help='kiem tra them bank doi dien con nguyen goc')
    ap.add_argument('--force', action='store_true', help='bo qua kiem tra phien ban/CRC')
    args = ap.parse_args()

    print('== CAU HINH ==')
    print('  host=%s user=%s' % (args.host, args.user))
    print('  mode=%s' % ('GO (se ghi flash)' if args.go else 'DRY-RUN (chi kiem tra)'))
    print('  action=%s' % ('RESTORE' if args.restore else 'PATCH'))

    neutral = load_payload('block129_cipher_crcneutral.bin')
    orig = load_payload('block129_cipher_orig.bin')

    t = login(args.host, args.user, args.pw, args.port)
    try:
        print('\n== NHAN DIEN BANK ==')
        base, src = detect_bank(t)
        if base not in BANKS:
            raise SystemExit('Khong nhan dien duoc bank (base=%s, src=%s)' %
                             (base, src))
        bank = BANKS[base]
        print('  bank %s  base=0x%X  (nguon: %s)' % (bank['name'], base, src))
        print('  rootfs=0x%X  block129=0x%X  header=0x%X' %
              (bank['rootfs'], bank['blk129'], bank['hdr']))

        print('\n== PREFLIGHT: header ==')
        hdr = read_bytes(t, '/dev/mtd0', bank['hdr'], 0x200, total=240)
        if len(hdr) != 0x200:
            raise SystemExit('Doc header that bai (len=%d)' % len(hdr))
        ver = hdr[0x10:0x20].split(b'\x00')[0]
        rsize = u32(hdr, 0x40)
        rcrc = u32(hdr, 0x48)
        hcrc = u32(hdr, 0x1fc)
        self_ok = (zlib.crc32(hdr[:0x1fc]) & 0xFFFFFFFF) == hcrc
        print('  version      : %r' % ver)
        print('  rootfs size  : 0x%X (mong doi 0x%X)' % (rsize, ROOTFS_SIZE))
        print('  rootfs CRC   : 0x%08X (mong doi 0x%08X)' % (rcrc, EXPECT_ROOTFS_CRC))
        print('  header CRC   : 0x%08X  self-check=%s' % (hcrc, self_ok))
        bad = []
        if EXPECT_VERSION not in ver:
            bad.append('version khong khop')
        if rsize != ROOTFS_SIZE:
            bad.append('rootfs size khong khop')
        if rcrc != EXPECT_ROOTFS_CRC:
            bad.append('rootfs CRC khong khop')
        if not self_ok:
            bad.append('header CRC hong')
        if bad:
            print('  !! CANH BAO: ' + '; '.join(bad))
            if not args.force:
                raise SystemExit('PREFLIGHT THAT BAI -- day khong phai firmware da kiem chung. '
                                 'Dung --force chi khi ban biet ro rang.')

        print('\n== PREFLIGHT: block 129 ==')
        cur = read_bytes(t, '/dev/mtd0', bank['blk129'], BLK)
        if len(cur) != BLK:
            raise SystemExit('Doc block129 that bai (len=%d)' % len(cur))
        if cur == neutral:
            state = 'patched'
            print('  trang thai: DA VA (khop ban CRC-neutral)')
        elif cur == orig:
            state = 'orig'
            print('  trang thai: NGUYEN GOC (khop ban goc)')
        else:
            state = 'unknown'
            print('  trang thai: KHONG KHOP (sha=%s)' % sha(cur)[:16])
            print('    goc    sha=%s' % sha(orig)[:16])
            print('    va     sha=%s' % sha(neutral)[:16])
            if not args.force:
                raise SystemExit('Block129 khong khop firmware da kiem chung. '
                                 'Khong the ap ban va co san.')

        if args.check_fallback:
            print('\n== PREFLIGHT: bank doi dien ==')
            for b2, info in BANKS.items():
                if b2 == base:
                    continue
                other = read_bytes(t, '/dev/mtd0', info['blk129'], BLK)
                if other == orig:
                    s2 = 'nguyen goc (fallback tot)'
                elif other == neutral:
                    s2 = 'da va (khong con fallback sach)'
                else:
                    s2 = 'khong khop (sha=%s)' % sha(other)[:16]
                print('  bank %s block129: %s' % (info['name'], s2))

        # ---------------- hanh dong ----------------
        if args.restore:
            target, label = orig, 'orig'
        else:
            target, label = neutral, 'neutral'

        print('\n== HANH DONG ==')
        if cur == target:
            print('  block129 da o trang thai mong muon (%s) -- khong can ghi.' % label)
        elif not args.go:
            print('  se ghi block129 (%s -> %s) tai 0x%X' % (state, label, bank['blk129']))
            print('  (dry-run) them --go de thuc hien.')
        else:
            write_block(t, target, bank['blk129'], '%s_%s' % (bank['name'], label))

        # ---------------- cay /usercfg (boot.sh + features/*) ----------------
        if not args.restore and not args.no_bootsh:
            print('\n== /usercfg (boot.sh + features) ==')
            if not args.go:
                push_tree(t, dry_run=True)
            else:
                if not push_tree(t):
                    raise SystemExit('Chep /usercfg that bai')
                run_m(t, 'rm -f ' + TMP_HEX, 60)

        # ---------------- reboot ----------------
        if args.reboot:
            print('\n== REBOOT ==')
            t.send('sync; reboot\n')
            time.sleep(2)
            try:
                t.close()
            except Exception:
                pass
            t = None
            dt = wait_port(args.host, args.port)
            if dt is None:
                print('  !! Router khong len lai trong thoi gian cho')
                return 4
            print('  telnet len sau %.0f giay' % dt)
            time.sleep(10)
            t = login(args.host, args.user, args.pw, args.port)
            verify_state(t)

        print('\n== KET QUA ==')
        if args.restore:
            print('  Khoi phuc block129 goc: %s' % ('XONG' if args.go else 'dry-run'))
        elif cur == neutral:
            print('  HOOK DA SAN SANG (block129 da va). Kiem tra /usercfg/boot.log sau reboot.')
        elif args.go:
            print('  DA GHI. Reboot va kiem tra /usercfg/boot.log.')
        else:
            print('  Chua ghi (dry-run). Them --go de thuc hien.')
        return 0
    finally:
        if t is not None:
            t.close()


def verify_state(t):
    for c in ['cat /proc/cmdline',
              'cat /proc/zte/verinfo/versionstates | sed -n "1,20p"',
              'cat /etc/inittab',
              'ls -l /usercfg/boot.sh /usercfg/boot.log 2>&1',
            'find /usercfg/features -maxdepth 2 -type f 2>/dev/null',
              'grep other /proc/mtd; mount | grep other; df -k /mnt/other',
              'cat /usercfg/boot.log']:
        print('\n=== %s ===' % c)
        print(txt(run_m(t, c, 120)))


if __name__ == '__main__':
    sys.exit(main())
