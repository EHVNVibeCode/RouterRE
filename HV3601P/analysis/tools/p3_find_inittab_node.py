#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quet cac block dau cua rootfs (/dev/mtd8 plaintext) de tim node cua ino 492."""
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402
from jffs2_patch import scan_nodes  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out', 'p3_backup')
LEN = int(os.environ.get('SCAN_LEN', '0x100000'), 0)  # mac dinh 1 MB
OFF = int(os.environ.get('SCAN_OFF', '0x0'), 0)


def read_region(t, off, n):
    cmd = ("hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' /dev/mtd8"
           % (off, n))
    t.send(cmd + '; echo __DONE__\n')
    data = b''
    start = time.time()
    last = start
    while time.time() - start < 1800:
        chunk = t.read(timeout=2.0)
        if chunk:
            data += chunk
            last = time.time()
        if b'__DONE__' in data.lower():
            break
        if time.time() - last > 30:
            break
    s = data.decode('latin1', 'replace')
    i = s.rfind('__DONE__')
    if i >= 0:
        s = s[:i]
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx)


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        raw = read_region(t, OFF, LEN)
        print('got', len(raw), 'bytes from 0x%X' % OFF)
        if len(raw) != LEN:
            raise SystemExit('doc that bai')
        open(os.path.join(OUT, 'rootfs_scan_0x%X_plain.bin' % OFF), 'wb').write(raw)
        nodes = scan_nodes(raw, 0, len(raw))
        print('valid nodes:', len(nodes))
        found = False
        for off, nt, totlen in nodes:
            if nt == 2:
                f = struct.unpack_from('<IIIHHIIIIIIIBBH', raw, off + 12)
                if f[1] == 492:
                    found = True
                    print('INODE ino=492 off=0x%X ver=%d isize=%d foff=%d csize=%d dsize=%d compr=%d mode=%o uid=%d gid=%d'
                          % (off, f[0], f[5], f[9], f[10], f[11], f[12], f[2], f[3], f[4]))
                    print('content:', repr(bytes(raw[off + 68:off + 68 + f[10]])))
            if nt == 1:
                pino, ver, ino, mctime = struct.unpack_from('<IIII', raw, off + 12)
                nsz = raw[off + 28]
                name = bytes(raw[off + 40:off + 40 + nsz])
                if name == b'inittab' or ino == 492:
                    found = True
                    print('DIRENT pino=%d ver=%d ino=%d name=%r off=0x%X'
                          % (pino, ver, ino, name, off))
        if not found:
            print('KHONG TIM THAY node ino=492 / dirent inittab trong 1MB dau')
    finally:
        t.close()


if __name__ == '__main__':
    main()
