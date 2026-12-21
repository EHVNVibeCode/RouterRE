#!/usr/bin/env python3
"""jffs2_crc_check.py - xac minh cach tinh data_crc/node_crc tren cac node co san."""
import sys, struct, binascii


def crc32(b, seed=0xffffffff):
    return (binascii.crc32(b, seed) & 0xffffffff) ^ 0xffffffff


d = open(sys.argv[1], 'rb').read()
off = 0
ok = bad = 0
checked = 0
while off < len(d) - 68:
    if d[off] == 0x85 and d[off + 1] == 0x19:
        nodetype, totlen, hcrc = struct.unpack_from('<HII', d, off + 2)
        if 68 <= totlen <= 0x400000 and off + totlen <= len(d) and (nodetype & 0x1fff) == 2:
            if crc32(d[off:off + 8]) == hcrc:
                (ino, version, mode, uid, gid, isize, atime, mtime, ctime,
                 offset, csize, dsize, compr, usercompr, flags) = struct.unpack_from(
                    '<IIIHHIIIIIIIBBH', d, off + 12)
                data_crc, node_crc = struct.unpack_from('<II', d, off + 60)
                calc_node = crc32(d[off:off + 60])
                calc_data = crc32(d[off + 68:off + 68 + csize])
                checked += 1
                if calc_node == node_crc and calc_data == data_crc:
                    ok += 1
                else:
                    bad += 1
                    if bad <= 5:
                        print('MISMATCH off=0x%x ino=%d ver=%d csize=%d: node %08x/%08x data %08x/%08x' % (
                            off, ino, version, csize, calc_node, node_crc, calc_data, data_crc))
                off += (totlen + 3) & ~3
                continue
    off += 4
print('checked=%d ok=%d bad=%d' % (checked, ok, bad))
