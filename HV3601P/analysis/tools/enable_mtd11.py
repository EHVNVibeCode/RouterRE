#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
enable_mtd11.py - thu format phan vung mtd11 (2 MB, all-FF) thanh JFFS2.

Ly do mtd11 mount EIO: JFFS2 tren NAND can cleanmarker 8 byte trong OOB.
Phan vung trong hoan toan -> khong co cleanmarker nao -> JFFS2 tu choi:
  "Cowardly refusing to erase blocks on filesystem with no valid JFFS2 nodes"

Cach lam:
  1. MEMERASE toan bo 2 MB (/dev/mtd11).
  2. Ghi OOB cleanmarker (AUTO_OOB) cho ca 16 erase block bang MEMWRITE.
  3. Mount JFFS2 rw, ghi file thu, unmount, mount lai, doc lai.

Mtd11 la phan vung "other" khong duoc mount/khong dung; thao tac co the
rollback bang cach erase lai.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\final\tools')

from tnclient import login                      # noqa: E402
from make_mtd_writer import build as build_erase  # noqa: E402
from make_oob_cleanmarker import build as build_oob  # noqa: E402

HOST = '192.168.22.253'
LOG = os.path.join(os.path.dirname(HERE), 'notes', 'mtd11_enable.txt')
DEV = '/dev/mtd11'
SIZE = 0x200000
ERASE = 0x20000
NBLK = SIZE // ERASE

buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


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


def push_batched(t, data, remote, chunk=400, batch=8, total=300):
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
        r = t.read_until([mk.encode()], idle=0.9, total=total)
        if mk.encode() not in r:
            raise RuntimeError('push batch %d/%d that bai' % (b // batch + 1, nb))
        log('    push batch %d/%d' % (b // batch + 1, nb))


def run_elf(t, elf, label):
    remote = '/tmp/%s' % label
    push_batched(t, elf, remote)
    back = read_bytes(t, remote, 0, len(elf))
    log('  pullback match=%s' % (back == elf))
    if back != elf:
        raise SystemExit('PULLBACK MISMATCH %s' % label)
    r = run_m(t, 'chmod 755 %s; sync; %s; echo RET=$?; sync' % (remote, remote), 900)
    out = txt(r)
    log('  exec: ' + out.strip().replace('\n', ' | '))
    m = re.search(r'RET=(\d+)', out)
    if not m:
        raise SystemExit('khong doc duoc RET cua %s' % label)
    return int(m.group(1))


def main():
    log('== ENABLE MTD11 ==')
    t = login(HOST, 'admin', 'admin')
    try:
        log('--- truoc khi lam ---')
        log(txt(run_m(t, 'cat /proc/mtd | grep mtd11; '
                        'hexdump -C -n 32 /dev/mtd11; '
                        'mount | grep mtd11')))

        log('\n--- 1) erase toan bo %d block ---' % NBLK)
        elf, _ = build_erase(b'', 0, DEV, do_erase=True, erase_len=SIZE, do_write=False)
        ret = run_elf(t, elf, 'mtd11_erase')
        log('  erase ret=%d' % ret)
        if ret != 0:
            raise SystemExit('ERASE THAT BAI ret=%d' % ret)

        log('\n--- 2) ghi OOB cleanmarker cho %d block ---' % NBLK)
        elf = build_oob(DEV, SIZE, ERASE)
        log('  elf=%d bytes blocks=%d' % (len(elf), NBLK))
        ret = run_elf(t, elf, 'mtd11_oobcm')
        log('  oob ret=%d' % ret)
        if ret != 0:
            raise SystemExit('OOB CLEANMARKER THAT BAI ret=%d' % ret)

        log('\n--- 3) mount + ghi thu ---')
        cmds = [
            'mount -t jffs2 %s /mnt; echo M=$?' % '/dev/mtdblock11',
            'df -k /mnt',
            'echo hello_mtd11 > /mnt/probe.txt; echo W=$?; sync',
            'ls -l /mnt; cat /mnt/probe.txt',
            'umount /mnt; echo U=$?',
            'mount -t jffs2 /dev/mtdblock11 /mnt; echo M2=$?',
            'ls -l /mnt; cat /mnt/probe.txt; umount /mnt; echo U2=$?',
        ]
        for c in cmds:
            log('$ ' + c)
            log(txt(run_m(t, c, 300)))
            log('')

        log('--- sau khi lam ---')
        log(txt(run_m(t, 'mount | grep -E "mtd11|/mnt"; '
                        'df -k /mnt 2>&1; '
                        'hexdump -C -n 32 /dev/mtd11')))
    finally:
        t.close()

    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    log('WROTE ' + LOG)


if __name__ == '__main__':
    main()
