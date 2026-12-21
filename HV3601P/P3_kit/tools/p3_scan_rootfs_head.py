#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc dau rootfs (/dev/mtd8 = view da giai ma) va tim inode/dirent cua /etc/inittab."""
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
HOST = '192.168.22.253'
LEN = 0x20000


def read_region(t, off, n):
    cmd = ("hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' /dev/mtd8"
           % (off, n))
    t.send(cmd + '; echo __DONE__\n')
    data = b''
    start = time.time()
    last = start
    while time.time() - start < 900:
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
    os.makedirs(OUT, exist_ok=True)
    t = login(HOST, 'admin', 'admin')
    try:
        raw = read_region(t, 0, LEN)
        print('rootfs head bytes:', len(raw))
        if len(raw) != LEN:
            raise SystemExit('doc that bai')
        open(os.path.join(OUT, 'rootfs_head_plain.bin'), 'wb').write(raw)
        nodes = scan_nodes(raw, 0, len(raw))
        print('valid nodes:', len(nodes))
        dirents = {}
        inodes = {}
        for off, nt, totlen in nodes:
            if nt == 1:
                pino, ver, ino, mctime = struct.unpack_from('<IIII', raw, off + 12)
                nsz = raw[off + 28]
                name = raw[off + 40:off + 40 + nsz]
                dirents.setdefault((pino, name), []).append((ver, ino, off))
            elif nt == 2:
                f = struct.unpack_from('<IIIHHIIIIIIIBBH', raw, off + 12)
                inodes.setdefault(f[1], []).append((f[0], off, totlen, f))
        print('dirent "etc" pino=1:', dirents.get((1, b'etc')))
        etc_ino = None
        for ver, ino, off in dirents.get((1, b'etc'), []):
            etc_ino = ino
        print('etc ino =', etc_ino)
        if etc_ino is None:
            print('KHONG TIM THAY /etc dirent')
            return
        key = (etc_ino, b'inittab')
        print('dirent inittab:', dirents.get(key))
        it_ino = None
        for ver, ino, off in dirents.get(key, []):
            it_ino = ino
        print('inittab ino =', it_ino)
        if it_ino is None:
            print('KHONG TIM THAY dirent inittab')
            return
        recs = inodes.get(it_ino, [])
        print('inode records for inittab: %d' % len(recs))
        for ver, off, totlen, f in sorted(recs):
            csize, dsize, compr = f[10], f[11], f[12]
            print('  off=0x%X ver=%d totlen=%d isize=%d foff=%d csize=%d dsize=%d compr=%d mode=%o uid=%d gid=%d'
                  % (off, ver, totlen, f[5], f[9], csize, dsize, compr, f[2], f[3], f[4]))
            if compr == 0:
                print('    content:', repr(bytes(raw[off + 68:off + 68 + csize])))
    finally:
        t.close()


if __name__ == '__main__':
    main()
