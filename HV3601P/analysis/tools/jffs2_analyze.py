#!/usr/bin/env python3
"""
jffs2_analyze.py - phân tích ảnh JFFS2 mtd8 để tìm chỗ trống an toàn
và lấy inode/version của một file cụ thể (mặc định /etc/rc).

Dùng: python jffs2_analyze.py <image> [path]
"""
import sys, os, zlib, struct, binascii

EB = 0x20000
NODETYPE_DIRENT = 1
NODETYPE_INODE = 2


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


def main():
    path = sys.argv[1]
    target = sys.argv[2] if len(sys.argv) > 2 else 'etc/rc'
    d = open(path, 'rb').read()
    end = len(d)
    nodes = scan_nodes(d, 0, end)
    print('image size: %d (0x%x), nodes: %d' % (end, end, len(nodes)))

    dirents = {}
    inode_nodes = {}
    for off, nt, totlen, rawtype in nodes:
        if nt == NODETYPE_DIRENT:
            pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
            nsize = d[off + 28]
            dtype = d[off + 29]
            name = d[off + 40:off + 40 + nsize].decode('latin1')
            if ino != 0:
                key = (pino, name)
                if key not in dirents or version > dirents[key][0]:
                    dirents[key] = (version, ino, dtype, off, totlen)
        elif nt == NODETYPE_INODE:
            (ino, version, mode, uid, gid, isize, atime, mtime, ctime,
             offset, csize, dsize, compr, usercompr, flags) = struct.unpack_from(
                '<IIIHHIIIIIIIBBH', d, off + 12)
            data_crc, node_crc = struct.unpack_from('<II', d, off + 60)
            inode_nodes.setdefault(ino, []).append(
                dict(off=off, totlen=totlen, version=version, isize=isize,
                     offset=offset, csize=csize, dsize=dsize, compr=compr,
                     data_crc=data_crc, node_crc=node_crc))

    # duong dan -> ino
    def find(pino, rel):
        items = sorted((n, v) for (p, n), v in dirents.items() if p == pino)
        for name, (ver, ino, dtype, off, totlen) in items:
            p = (rel + '/' + name).lstrip('/')
            if p == target.lstrip('/'):
                return ino, dtype, off, ver
            if dtype == 4:
                r = find(ino, p)
                if r:
                    return r
        return None

    tgt = find(1, '')
    print('target %r -> %r' % (target, tgt))
    if not tgt:
        return
    ino, dtype, doff, dver = tgt
    cnt = inode_nodes.get(ino, [])
    print('inode %d: %d nodes, max version %d' % (ino, len(cnt), max(n['version'] for n in cnt) if cnt else -1))
    for n in sorted(cnt, key=lambda x: x['version']):
        print('  off=0x%-8x ver=%-4d offset=%-6d csize=%-5d dsize=%-5d compr=%d totlen=%d' % (
            n['off'], n['version'], n['offset'], n['csize'], n['dsize'], n['compr'], n['totlen']))

    # phan tich eraseblock
    nblocks = (end + EB - 1) // EB
    print('\neraseblocks: %d' % nblocks)
    live = [0] * nblocks
    for off, nt, totlen, rawtype in nodes:
        live[off // EB] += (totlen + 3) & ~3
    free_blocks = []
    for b in range(nblocks):
        s = b * EB
        e = min(s + EB, end)
        blk = d[s:e]
        ff = blk.count(0xFF)
        if ff == len(blk):
            free_blocks.append(b)
    print('fully-0xFF eraseblocks: %d -> %s' % (len(free_blocks), free_blocks[:20]))
    print('\nper-block live bytes (last 25 blocks):')
    for b in range(max(0, nblocks - 25), nblocks):
        s = b * EB
        e = min(s + EB, end)
        ff = d[s:e].count(0xFF)
        print('  block %2d off=0x%07x size=%6d live=%6d ff=%6d %s' % (
            b, s, e - s, live[b], ff, 'FREE' if ff == e - s else ''))


if __name__ == '__main__':
    main()
