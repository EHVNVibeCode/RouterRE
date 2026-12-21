#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
push_usercfg.py -- chép cây /usercfg (boot.sh + features/*) lên router qua telnet.

Dùng khi router đã có hook boot (/etc/inittab -> /usercfg/boot.sh) và chỉ cần
cập nhật nội dung các feature. Không ghi flash, chỉ ghi vào phân vùng rw mtd4.

Ví dụ:
  python push_usercfg.py --host 192.168.22.253
  python push_usercfg.py --host 192.168.22.253 --dry-run

Có thể import: push_tree(t, ...) dùng lại từ flash_hook.py.
"""
import argparse
import binascii
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from tnclient import login                      # noqa: E402

LOCAL_UC = os.path.join(ROOT, 'usercfg')
REMOTE_UC = '/usercfg'
TMP_HEX = '/var/usercfg.hex'


def collect(local_root=LOCAL_UC, remote_root=REMOTE_UC):
    """Trả về [(đường dẫn tương đối, file local, file remote, mode)]."""
    out = []
    for dirpath, dirnames, filenames in os.walk(local_root):
        dirnames.sort()
        for name in sorted(filenames):
            lp = os.path.join(dirpath, name)
            rel = os.path.relpath(lp, local_root).replace('\\', '/')
            mode = 0o755 if name.endswith('.sh') else 0o644
            out.append((rel, lp, remote_root + '/' + rel, mode))
    return out


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def read_bytes(t, path, off, n, total=300):
    r = txt(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                    % (off, n, path), total=total)).replace('\r', '')
    hx = ''.join(l.strip() for l in r.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''


def send_hex(t, data, remote):
    """Ghi data vào remote bằng hex + sed/printf của busybox."""
    hx = binascii.hexlify(data).decode()
    lines = [hx[i:i + 32] for i in range(0, len(hx), 32)]
    t.send("cat > %s << 'XEOF'\n" % TMP_HEX)
    time.sleep(0.2)
    for i in range(0, len(lines), 64):
        t.send('\n'.join(lines[i:i + 64]) + '\n')
        time.sleep(0.05)
    t.send('XEOF\n')
    time.sleep(0.3)
    t.read_until([b'XEOF'], idle=0.5, total=5)

    # xác nhận file hex đã nhận đủ trước khi giải mã
    m = re.search(r'HSZ=(\d+)', txt(run_m(t, 'echo HSZ=$(wc -c < %s)' % TMP_HEX, 60)))
    if not m or int(m.group(1)) != len(hx):
        raise RuntimeError('hex upload sai (%s/%d)' % (m.group(1) if m else '?', len(hx)))

    t.send('mkdir -p $(dirname %s); : > %s\n' % (remote, remote))
    time.sleep(0.2)
    t.send("sed 's/../\\\\x&/g' %s | while IFS= read -r l; do printf \"$l\" >> %s; done\n"
           % (TMP_HEX, remote))
    t.read_until([b'# '], idle=1.0, total=600)


def verify(t, data, remote):
    """So khớp kích thước + 32 byte đầu + 32 byte cuối."""
    m = re.search(r'SZ=(\d+)', txt(run_m(t, 'echo SZ=$(wc -c < %s)' % remote, 60)))
    got = int(m.group(1)) if m else -1
    if got != len(data):
        return False, 'size %d != %d' % (got, len(data))
    n = min(32, len(data))
    if read_bytes(t, remote, 0, n) != data[:n]:
        return False, 'head mismatch'
    if len(data) > n and read_bytes(t, remote, len(data) - n, n) != data[-n:]:
        return False, 'tail mismatch'
    return True, 'ok'


def push_tree(t, local_root=LOCAL_UC, remote_root=REMOTE_UC, dry_run=False, log=print):
    files = collect(local_root, remote_root)
    ok = True
    for rel, local, remote, mode in files:
        with open(local, 'rb') as f:
            data = f.read()
        if dry_run:
            log('  se chep %-58s %7d B' % (remote, len(data)))
            continue
        log('  %-58s %7d B' % (remote, len(data)))
        send_hex(t, data, remote)
        run_m(t, 'chmod %o %s' % (mode, remote), 60)
        good, why = verify(t, data, remote)
        if not good:
            log('    !! LOI: %s' % why)
            ok = False
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='192.168.22.253')
    ap.add_argument('--user', default='admin')
    ap.add_argument('--pw', default='admin')
    ap.add_argument('--port', type=int, default=23)
    ap.add_argument('--dry-run', action='store_true', help='chi liet ke file')
    args = ap.parse_args()

    files = collect()
    print('== /usercfg: %d file ==' % len(files))
    if args.dry_run:
        push_tree(None, dry_run=True)
        return 0

    t = login(args.host, args.user, args.pw, args.port)
    try:
        ok = push_tree(t)
        run_m(t, 'rm -f ' + TMP_HEX, 60)
    finally:
        t.close()
    print('ALL_OK' if ok else 'HAS_ERRORS')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
