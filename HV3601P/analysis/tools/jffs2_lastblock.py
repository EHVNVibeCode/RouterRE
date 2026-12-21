#!/usr/bin/env python3
"""Phan tich erase block cuoi cua anh JFFS2: node nao, ino nao, con live khong."""
import sys, struct, binascii

def crc32(b, seed=0xffffffff):
    return (binascii.crc32(b, seed) & 0xffffffff) ^ 0xffffffff

def scan(d, start, end):
    nodes, off = [], start
    while off < end - 12:
        if d[off] == 0x85 and d[off+1] == 0x19:
            nt, totlen, hcrc = struct.unpack_from('<HII', d, off+2)
            if 12 <= totlen <= 0x400000 and off + totlen <= end:
                if crc32(d[off:off+8]) == hcrc:
                    nodes.append((off, nt & 0x1fff, totlen))
                    off += (totlen + 3) & ~3
                    continue
        off += 4
    return nodes

path = sys.argv[1]
d = open(path, 'rb').read()
EB = 0x20000
blk = int(sys.argv[2], 0) if len(sys.argv) > 2 else (len(d) // EB - 1)
s = blk * EB
e = min(s + EB, len(d))

allnodes = scan(d, 0, len(d))
# map ino -> highest version per (ino, offset)
best = {}
for off, nt, totlen in allnodes:
    if nt == 2:
        f = struct.unpack_from('<IIIHHIIIIIIIBBH', d, off + 12)
        ino, ver, offset = f[0], f[1], f[9]
        best[(ino, offset)] = max(best.get((ino, offset), -1), ver)

# dirent -> path
dirents = {}
for off, nt, totlen in allnodes:
    if nt == 1:
        pino, ver, ino, mct = struct.unpack_from('<IIII', d, off + 12)
        nsize = d[off+28]
        name = d[off+40:off+40+nsize].decode('latin1')
        k = (pino, name)
        if k not in dirents or ver > dirents[k][0]:
            dirents[k] = (ver, ino)
paths = {}
def walk(pino, rel):
    for (p, n), (ver, ino) in dirents.items():
        if p != pino:
            continue
        pp = (rel + '/' + n).lstrip('/')
        paths.setdefault(ino, '/' + pp)
        walk(ino, pp)
walk(1, '')

nodes = scan(d, s, e)
print('block %d: 0x%x .. 0x%x, nodes=%d' % (blk, s, e, len(nodes)))
print('%-10s %-4s %-8s %-6s %-6s %-6s %s' % ('offset', 'type', 'ino', 'ver', 'totlen', 'live', 'path'))
live_count = 0
inos = set()
for off, nt, totlen in nodes:
    if nt == 2:
        f = struct.unpack_from('<IIIHHIIIIIIIBBH', d, off + 12)
        ino, ver, offset = f[0], f[1], f[9]
        live = (best.get((ino, offset), -1) == ver)
        live_count += 1 if live else 0
        inos.add(ino)
        print('0x%-8x inode %-8d %-6d %-6d %-6s %s' % (off, ino, ver, totlen, 'LIVE' if live else 'obsolete', paths.get(ino, '?')))
    else:
        print('0x%-8x dirent %-7s %-6s %-6d' % (off, '', '', totlen))
print('\nunique inodes in block: %d' % len(inos))
print('live inode nodes in block: %d / %d' % (live_count, sum(1 for n in nodes if n[1] == 2)))
print('inodes:', sorted(inos))
print('paths:', sorted(set(paths.get(i, '?') for i in inos)))
