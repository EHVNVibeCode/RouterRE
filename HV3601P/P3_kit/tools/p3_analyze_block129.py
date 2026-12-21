#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Giai ma + quet node JFFS2 trong block129 cua firmware P3."""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from jffs2_patch import scan_nodes, crc32  # noqa: E402
from Crypto.Cipher import AES  # noqa: E402

BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, 'out', 'p3_backup')
KEY = b'HV3601P9ad923b86'


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def main():
    raw = open(os.path.join(OUT, 'bankA_blk129.bin'), 'rb').read()
    hdr = open(os.path.join(OUT, 'bankA_header.bin'), 'rb').read()
    ver = hdr[0x10:0x20].split(b'\x00')[0]
    print('header version : %r' % ver)
    print('rootfs size    : 0x%X' % u32(hdr, 0x40))
    print('rootfs CRC     : 0x%08X' % u32(hdr, 0x48))
    print('header CRC     : 0x%08X self_ok=%s' % (
        u32(hdr, 0x1fc), (zlib.crc32(hdr[:0x1fc]) & 0xffffffff) == u32(hdr, 0x1fc)))

    plain = AES.new(KEY, AES.MODE_ECB).decrypt(raw)
    print('\nplain first 16 :', plain[:16].hex(' '))
    print('plain last  16 :', plain[-16:].hex(' '))
    print('FF count       : %d / %d' % (plain.count(b'\xff'), len(plain)))

    nodes = scan_nodes(plain, 0, len(plain))
    print('\nvalid JFFS2 nodes: %d' % len(nodes))
    last_end = 0
    for off, nt, totlen in nodes:
        last_end = max(last_end, off + totlen)
        extra = ''
        if nt == 1:  # dirent
            pino, version, ino, mctime = struct.unpack_from('<IIII', plain, off + 12)
            nsz = plain[off + 28]
            name = plain[off + 40:off + 40 + nsz]
            extra = ' pino=%d ver=%d ino=%d name=%r' % (pino, version, ino, name)
        elif nt == 2:  # inode
            f = struct.unpack_from('<IIIHHIIIIIIIBBH', plain, off + 12)
            extra = (' ino=%d ver=%d isize=%d foff=%d csize=%d dsize=%d mode=%o'
                     % (f[1], f[0], f[5], f[9], f[10], f[11], f[2]))
        print('  0x%06x type=0x%04x len=%5d%s' % (off, nt, totlen, extra))
    print('last node end  : 0x%X (0x20000 - 0x%X free)' % (last_end, 0x20000 - last_end))

    # tim node co noi dung chua 'inittab'
    print('\nnodes chua chuoi "inittab" hoac "/usercfg/boot.sh":')
    for off, nt, totlen in nodes:
        blob = plain[off:off + totlen]
        if b'inittab' in blob or b'boot.sh' in blob:
            print('  0x%06x type=0x%04x len=%d' % (off, nt, totlen))
            print('   ', repr(blob[-160:]))

    # kiem tra node crc hop le
    bad = 0
    for off, nt, totlen in nodes:
        if crc32(plain[off:off + 8]) != struct.unpack_from('<I', plain, off + 8)[0]:
            bad += 1
    print('\nhdr_crc bad nodes: %d' % bad)


if __name__ == '__main__':
    main()
