#!/usr/bin/env python3
"""
jffs2x.py - Trình trích xuất JFFS2 cho firmware ZTE HV3601P.

Lý do: JFFS2 của ZTE dùng biến thể CRC (crc32 init/xor 0xffffffff) nên
jefferson/binwalk báo "không tìm thấy node". Script này quét node thủ công.

Hỗ trợ nén: NONE/COPY(0,4), ZERO(1), RTIME(2), ZLIB(6), LZO(7, lzallright),
LZMA(8, raw LZMA1 có 5 byte props).
Hỗ trợ loại dirent: thư mục (4), file (8), symlink (10).

Dùng:
    python jffs2x.py <image.bin> <start> <end> <outdir>
Ví dụ:
    python jffs2x.py mtd8_rootfs.bin 0 0x1040000 rootfs
"""
import sys, os, zlib, struct, binascii, lzma

try:
    from lzallright import LZOCompressor
except Exception:
    LZOCompressor = None


def crc32(b):
    # biến thể CRC của ZTE
    return ((binascii.crc32(b, 0xffffffff) & 0xffffffff) ^ 0xffffffff)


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
        if LZOCompressor is None:
            raise RuntimeError("LZO: thiếu lzallright")
        # lzallright cần gợi ý kích thước đầu ra
        try:
            return LZOCompressor.decompress(data, dsize)
        except TypeError:
            return LZOCompressor().decompress(data, dsize)
    if compr == 2:
        out = bytearray(data)
        positions = [0, 0, 0, 0]
        p = 0
        while p < len(out):
            value = out[p]
            out[p] = (value - positions[0]) & 0xff
            positions[0] = value
            p += 1
            if value == 0:
                continue
            high = value
            while True:
                p += 1
                if p >= len(out):
                    break
                positions[1] = (positions[1] + high) & 0xff
                out[p] = (out[p] - positions[1]) & 0xff
                if out[p] != 0xff:
                    break
        return bytes(out)
    raise RuntimeError("compr không hỗ trợ: %d" % compr)


def extract(path, start, end, outdir):
    d = open(path, 'rb').read()
    end = min(end, len(d))
    nodes = scan_nodes(d, start, end)
    print("nodes:", len(nodes))
    types = {}
    dirents = {}   # (pino, name) -> (version, ino, type)
    inodes = {}    # ino -> dict(mode, uid, gid, isize, pages)
    for off, nt, totlen, rawtype in nodes:
        types[nt] = types.get(nt, 0) + 1
        if nt == 1:
            pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
            nsize = d[off + 28]
            dtype = d[off + 29]
            name = d[off + 40:off + 40 + nsize].decode('latin1')
            if ino != 0:  # ino==0 là dirent xoá
                key = (pino, name)
                if key not in dirents or version > dirents[key][0]:
                    dirents[key] = (version, ino, dtype)
        elif nt == 2:
            (ino, version, mode, uid, gid, isize, atime, mtime, ctime,
             offset, csize, dsize, compr, usercompr, flags) = struct.unpack_from(
                '<IIIHHIIIIIIIBBH', d, off + 12)
            rec = inodes.setdefault(ino, {'mode': mode, 'uid': uid, 'gid': gid,
                                          'isize': isize, 'pages': {}})
            rec['mode'] = mode
            rec['isize'] = max(rec['isize'], isize)
            if offset not in rec['pages'] or version > rec['pages'][offset][0]:
                data = d[off + 68:off + 68 + csize]
                rec['pages'][offset] = (version, compr, data, dsize)
    print("types:", types, "inodes:", len(inodes), "dirents:", len(dirents))

    os.makedirs(outdir, exist_ok=True)
    stats = {'files': 0, 'dirs': 0, 'links': 0, 'nodes': 0, 'missing': 0}
    errlog = []

    def build(pino, rel):
        items = sorted([(n, v) for (p, n), v in dirents.items() if p == pino])
        for name, (ver, ino, dtype) in items:
            p = os.path.join(outdir, rel, name)
            if dtype == 4:
                os.makedirs(p, exist_ok=True)
                stats['dirs'] += 1
                build(ino, os.path.join(rel, name))
            elif dtype == 8:
                rec = inodes.get(ino)
                if not rec:
                    stats['missing'] += 1
                    errlog.append('missing inode: %s (ino %d)' % (p, ino))
                    continue
                buf = bytearray(rec['isize'])
                for offset, (v, compr, data, dsize) in sorted(rec['pages'].items()):
                    try:
                        raw = decompress(compr, data, dsize)
                    except Exception as e:
                        errlog.append('decomp fail %s off=%d compr=%d: %s' % (p, offset, compr, e))
                        raw = b''
                    if offset + len(raw) > len(buf):
                        buf.extend(b'\x00' * (offset + len(raw) - len(buf)))
                    buf[offset:offset + len(raw)] = raw
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(buf)
                try:
                    os.chmod(p, rec['mode'] & 0o7777)
                except Exception:
                    pass
                stats['files'] += 1
            elif dtype == 10:
                rec = inodes.get(ino)
                if not rec:
                    stats['missing'] += 1
                    errlog.append('missing symlink inode: %s (ino %d)' % (p, ino))
                    continue
                buf = bytearray(rec['isize'])
                for offset, (v, compr, data, dsize) in sorted(rec['pages'].items()):
                    try:
                        raw = decompress(compr, data, dsize)
                    except Exception as e:
                        errlog.append('decomp fail (link) %s: %s' % (p, e))
                        raw = b''
                    if offset + len(raw) > len(buf):
                        buf.extend(b'\x00' * (offset + len(raw) - len(buf)))
                    buf[offset:offset + len(raw)] = raw
                target = bytes(buf).decode('latin1')
                os.makedirs(os.path.dirname(p), exist_ok=True)
                try:
                    os.symlink(target, p)
                    stats['links'] += 1
                except Exception:
                    # Windows không có quyền tạo symlink: ghi target ra file .link
                    with open(p + '.link', 'w', encoding='latin1', newline='\n') as f:
                        f.write(target)
                    stats['links'] += 1
            else:
                stats['nodes'] += 1

    build(1, '')
    print("stats:", stats)
    if errlog:
        print("errors:", len(errlog))
        with open(os.path.join(outdir, '_extract_errors.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(errlog) + '\n')
    print("done ->", outdir)


if __name__ == '__main__':
    extract(sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0), sys.argv[4])
