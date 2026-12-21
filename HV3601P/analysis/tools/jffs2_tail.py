#!/usr/bin/env python3
"""jffs2_tail.py - xem layout cac node trong eraseblock cuoi cung cua anh JFFS2."""
import sys, struct, binascii


def crc32(b, seed=0xffffffff):
    return (binascii.crc32(b, seed) & 0xffffffff) ^ 0xffffffff


def scan_nodes(d, start, end):
    nodes = []
    off = start
    while off < end - 12:
        if d[off] == 0x85 and d[off + 1] == 0x19:
            nodetype, totlen, hcrc = struct.unpack_from('<HII', d, off + 2)
            if 12 <= totlen <= 0x400000 and off + totlen <= end:
                if crc32(d[off:off + 8]) == hcrc:
                    nodes.append((off, nodetype & 0x1fff, totlen, nodetype))
                    off += (totlen + 3) & ~3
                    continue
        off += 4
    return nodes


path = sys.argv[1]
d = open(path, 'rb').read()
EB = 0x20000
last_start = (len(d) - 1) // EB * EB
nodes = [n for n in scan_nodes(d, last_start, len(d))]
print('last block start=0x%x end=0x%x' % (last_start, len(d)))
print('nodes in last block:', len(nodes))
for off, nt, totlen, rawtype in nodes:
    print('  off=0x%-8x type=%-3d totlen=%-6d end=0x%x' % (off, nt, totlen, off + totlen))
if nodes:
    last_end = nodes[-1][0] + nodes[-1][2]
    aligned = (last_end + 3) & ~3
    print('last node end=0x%x aligned=0x%x' % (last_end, aligned))
    tail = d[aligned:]
    print('tail len=%d allFF=%s' % (len(tail), all(b == 0xFF for b in tail)))
    # find first non-FF in tail
    for i, b in enumerate(tail):
        if b != 0xFF:
            print('first non-FF in tail at +%d (0x%x) = 0x%02x' % (i, aligned + i, b))
            break
    else:
        print('tail fully 0xFF')
# also check whole image tail
print('image last 32 bytes:', d[-32:].hex())
