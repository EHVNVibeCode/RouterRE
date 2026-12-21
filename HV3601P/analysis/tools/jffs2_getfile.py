#!/usr/bin/env python3
"""jffs2_getfile.py - in thong tin inode + noi dung 1 file trong anh JFFS2."""
import sys, struct, binascii, zlib, lzma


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
                    nodes.append((off, nodetype & 0x1fff, totlen))
                    off += (totlen + 3) & ~3
                    continue
        off += 4
    return nodes


def decompress(compr, data, dsize):
    if compr in (0, 4):
        return data
    if compr == 1:
        return b'\x00' * dsize
    if compr == 6:
        return zlib.decompress(data)
    if compr == 8:
        props = data[:5]
        filt = lzma._decode_filter_properties(lzma.FILTER_LZMA1, props)
        return lzma.decompress(data[5:], format=lzma.FORMAT_RAW, filters=[filt])
    if compr == 7:
        from lzallright import LZOCompressor
        try:
            return LZOCompressor.decompress(data, dsize)
        except TypeError:
            return LZOCompressor().decompress(data, dsize)
    raise RuntimeError('compr %d' % compr)


d = open(sys.argv[1], 'rb').read()
target = sys.argv[2]
nodes = scan_nodes(d, 0, len(d))
dirents = {}
inodes = {}
for off, nt, totlen in nodes:
    if nt == 1:
        pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
        nsize = d[off + 28]
        dtype = d[off + 29]
        name = d[off + 40:off + 40 + nsize].decode('latin1')
        if ino != 0:
            k = (pino, name)
            if k not in dirents or version > dirents[k][0]:
                dirents[k] = (version, ino, dtype)
    elif nt == 2:
        rec = struct.unpack_from('<IIIHHIIIIIIIBBH', d, off + 12)
        ino, version = rec[0], rec[1]
        r = inodes.setdefault(ino, {'nodes': []})
        r['nodes'].append((off, totlen, rec))


def find(pino, rel):
    for (p, n), (ver, ino, dtype) in sorted(dirents.items()):
        if p != pino:
            continue
        path = (rel + '/' + n).lstrip('/')
        if path == target.strip('/'):
            return ino, dtype
        if dtype == 4:
            r = find(ino, path)
            if r:
                return r
    return None


r = find(1, '')
print('target:', target, '->', r)
if not r:
    sys.exit(1)
ino = r[0]
recs = sorted(inodes[ino]['nodes'], key=lambda x: x[2][1])
for off, totlen, rec in recs:
    (i_ino, version, mode, uid, gid, isize, atime, mtime, ctime,
     offset, csize, dsize, compr, usercompr, flags) = rec
    print('node off=0x%x totlen=%d ver=%d mode=0%o uid=%d gid=%d isize=%d atime=%d mtime=%d ctime=%d offset=%d csize=%d dsize=%d compr=%d ucompr=%d flags=0x%x' % (
        off, totlen, version, mode, uid, gid, isize, atime, mtime, ctime, offset, csize, dsize, compr, usercompr, flags))
# ghep noi dung
buf = bytearray(max(x[2][5] for x in recs))
for off, totlen, rec in recs:
    offset, csize, dsize, compr = rec[9], rec[10], rec[11], rec[12]
    raw = decompress(compr, d[off + 68:off + 68 + csize], dsize)
    buf[offset:offset + len(raw)] = raw
print('content (%d bytes):' % len(buf))
sys.stdout.write(bytes(buf).decode('latin1'))
print('\n--- end ---')
