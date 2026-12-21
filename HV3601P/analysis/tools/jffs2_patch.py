#!/usr/bin/env python3
"""
jffs2_patch.py - tao node JFFS2 moi de thay noi dung mot file trong rootfs,
ghi vao vung trong o cuoi phan vung (append-only, khong xoa gi).

Vi JFFS2 chon node co version cao nhat cho moi (ino, offset), ta chi can
append mot inode node moi voi version = max+1 vao vung 0xFF.

Dung:
    python jffs2_patch.py <image_goc> <out_image> <path> <newcontent_file> <write_offset>
"""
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
                    nodes.append((off, nodetype & 0x1fff, totlen))
                    off += (totlen + 3) & ~3
                    continue
        off += 4
    return nodes


def make_node(ino, version, mode, uid, gid, data, isize=None,
              atime=0, mtime=0, ctime=0):
    """Bytes cua mot jffs2_raw_inode hoan chinh: header 68 byte + data."""
    if isize is None:
        isize = len(data)
    totlen = 68 + len(data)
    h = bytearray(68)
    struct.pack_into('<H', h, 0, 0x1985)     # magic
    # JFFS2_NODETYPE_INODE = JFFS2_FEATURE_INCOMPAT(0xC000) |
    #                        JFFS2_NODE_ACCURATE(0x2000) | 2 = 0xE002
    # Kernel so sanh CHINH XAC gia tri nay; 0x8002 se bi coi la dirty space.
    struct.pack_into('<H', h, 2, 0xE002)     # JFFS2_NODETYPE_INODE
    struct.pack_into('<I', h, 4, totlen)
    struct.pack_into('<I', h, 8, 0)          # hdr_crc (tinh sau)
    struct.pack_into('<I', h, 12, ino)
    struct.pack_into('<I', h, 16, version)
    struct.pack_into('<I', h, 20, mode)
    struct.pack_into('<H', h, 24, uid)
    struct.pack_into('<H', h, 26, gid)
    struct.pack_into('<I', h, 28, isize)
    struct.pack_into('<I', h, 32, atime)
    struct.pack_into('<I', h, 36, mtime)
    struct.pack_into('<I', h, 40, ctime)
    struct.pack_into('<I', h, 44, 0)         # offset
    struct.pack_into('<I', h, 48, len(data))  # csize
    struct.pack_into('<I', h, 52, len(data))  # dsize
    h[56] = 0                                # compr = NONE
    h[57] = 0                                # usercompr
    struct.pack_into('<H', h, 58, 0)         # flags
    struct.pack_into('<I', h, 60, crc32(data))  # data_crc
    struct.pack_into('<I', h, 8, crc32(bytes(h[:8])))   # hdr_crc
    struct.pack_into('<I', h, 64, crc32(bytes(h[:60])))  # node_crc
    return bytes(h) + data


def main():
    src, dst, target, content_file, woff = sys.argv[1:6]
    woff = int(woff, 0)
    d = bytearray(open(src, 'rb').read())
    newc = open(content_file, 'rb').read()
    nodes = scan_nodes(d, 0, len(d))

    dirents = {}
    for off, nt, totlen in nodes:
        if nt == 1:
            pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
            nsize = d[off + 28]
            name = d[off + 40:off + 40 + nsize].decode('latin1')
            if ino:
                k = (pino, name)
                if k not in dirents or version > dirents[k][0]:
                    dirents[k] = (version, ino)

    def find(pino, rel):
        for (p, n), (ver, ino) in dirents.items():
            if p != pino:
                continue
            path = (rel + '/' + n).lstrip('/')
            if path == target.strip('/'):
                return ino
            if ino != 0:
                r = find(ino, path)
                if r:
                    return r
        return None

    ino = find(1, '')
    assert ino is not None, 'khong tim thay %s' % target
    recs = []
    for off, nt, totlen in nodes:
        if nt == 2:
            f = struct.unpack_from('<IIIHHIIIIIIIBBH', d, off + 12)
            if f[0] == ino:
                recs.append((off, totlen, f))
    last = max(recs, key=lambda x: x[2][1])
    f = last[2]
    mode, uid, gid = f[2], f[3], f[4]
    atime, mtime, ctime = f[6], f[7], f[8]
    ver = max(x[2][1] for x in recs) + 1
    node = make_node(ino, ver, mode, uid, gid, newc, isize=len(newc),
                     atime=atime, mtime=mtime, ctime=ctime)
    node += b'\x00' * ((4 - len(node) % 4) % 4)

    region = d[woff:woff + len(node)]
    assert len(region) == len(node)
    assert all(b == 0xFF for b in region), 'vung dich khong phai 0xFF'
    assert woff % 4 == 0, 'offset khong can 4 byte'
    d[woff:woff + len(node)] = node
    open(dst, 'wb').write(d)
    print('ino=%d ver=%d mode=0%o data=%d node=%d -> off=0x%x' % (
        ino, ver, mode, len(newc), len(node), woff))
    print('wrote', dst)


if __name__ == '__main__':
    main()
