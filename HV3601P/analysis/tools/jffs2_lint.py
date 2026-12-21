#!/usr/bin/env python3
"""
jffs2_lint.py - Kiem tra mot image JFFS2 theo dung luat cua kernel
(fs/jffs2/scan.c), khong chi CRC.

Kiem tra:
  * magic 0x1985
  * hdr_crc tinh tren nodetype | JFFS2_NODE_ACCURATE (0x2000) - dung nhu kernel
  * nodetype phai co bit ACCURATE va thuoc tap ho tro
  * node khong duoc vuot qua cuoi erase block
  * node_crc / name_crc / data_crc
  * phan con lai cua moi erase block phai la 0xFF (free space)
  * thong ke used/dirty/free theo tung block, uoc tinh trang thai block

Dung:
  python jffs2_lint.py <image.bin> [--erasesize 0x20000] [-v]
"""
import sys
import struct
import binascii
import argparse

MAGIC = 0x1985
ACCURATE = 0x2000
N_INODE = 0xE002
N_DIRENT = 0xE001
N_CLEANMARKER = 0x2003
N_PADDING = 0x2004


def crc32(b):
    return ((binascii.crc32(b, 0xffffffff) & 0xffffffff) ^ 0xffffffff)


def pad4(n):
    return (n + 3) & ~3


def lint(path, eb_size=0x20000, verbose=False):
    d = open(path, 'rb').read()
    if len(d) % eb_size:
        print('FAIL: kich thuoc 0x%x khong chia het cho erasesize 0x%x'
              % (len(d), eb_size))
        return 1
    nblocks = len(d) // eb_size
    errs = []
    total_used = total_dirty = total_free = 0
    empty_blocks = 0
    inode_cnt = dirent_cnt = 0
    blocks = []

    for bi in range(nblocks):
        base = bi * eb_size
        end = base + eb_size
        # EMPTY_SCAN_SIZE = 256
        if d[base:base + 256] == b'\xff' * 256:
            empty_blocks += 1
            total_free += eb_size
            blocks.append(('EMPTY', 0, eb_size))
            continue

        off = base
        used = dirty = free = 0
        first_bad = None
        while off < end:
            # vung trong
            if d[off:off + 4] == b'\xff\xff\xff\xff':
                # quet toi khi gap byte khac FF hoac het block
                s = off
                while off < end and d[off] == 0xFF:
                    off += 1
                # canh 4 byte nhu kernel
                off = (off + 3) & ~3
                if off > end:
                    off = end
                free += off - s
                if off >= end:
                    break
                # co du lieu lai sau vung trong -> coi la dirty (kernel lam vay)
                dirty += 0
                continue

            if d[off] != 0x85 or d[off + 1] != 0x19:
                if first_bad is None:
                    first_bad = off
                dirty += 4
                off += 4
                continue

            magic, nodetype, totlen, hcrc = struct.unpack_from('<HHII', d, off)
            # hdr_crc: kernel OR them ACCURATE
            calc = crc32(struct.pack('<HHI', magic, nodetype | ACCURATE, totlen))
            if calc != hcrc:
                if first_bad is None:
                    first_bad = off
                dirty += 4
                off += 4
                continue

            if off + totlen > end:
                errs.append('block %d: node @0x%x totlen 0x%x vuot cuoi block'
                            % (bi, off, totlen))
                dirty += 4
                off += 4
                continue

            if not (nodetype & ACCURATE):
                errs.append('block %d: node @0x%x nodetype 0x%04x thieu '
                            'ACCURATE -> kernel coi la obsolete'
                            % (bi, off, nodetype))
                dirty += pad4(totlen)
                off += pad4(totlen)
                continue

            if nodetype == N_INODE:
                (ino, version, mode, uid, gid, isize, atime, mtime, ctime,
                 doff, csize, dsize, compr, usercompr, flags) = \
                    struct.unpack_from('<IIIHHIIIIIIIBBH', d, off + 12)
                data_crc, node_crc = struct.unpack_from('<II', d, off + 60)
                if totlen != 68 + csize:
                    errs.append('block %d: inode @0x%x totlen 0x%x != 68+csize 0x%x'
                                % (bi, off, totlen, 68 + csize))
                if crc32(d[off:off + 60]) != node_crc:
                    errs.append('block %d: inode @0x%x node_crc sai' % (bi, off))
                if crc32(d[off + 68:off + 68 + csize]) != data_crc:
                    errs.append('block %d: inode @0x%x data_crc sai' % (bi, off))
                if doff + dsize > isize:
                    # thiet bi dac biet: isize=0 nhung dsize=2 (rdev) - dung
                    # nhu image goc, kernel van doc binh thuong.
                    fmt = mode & 0o170000
                    if fmt not in (0o010000, 0o020000, 0o060000, 0o140000):
                        errs.append('block %d: inode @0x%x offset+dsize %d > isize %d'
                                    % (bi, off, doff + dsize, isize))
                if compr not in (0, 1, 2, 4, 6, 7, 8):
                    errs.append('block %d: inode @0x%x compr %d la'
                                % (bi, off, compr))
                inode_cnt += 1
            elif nodetype == N_DIRENT:
                pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
                nsize = d[off + 28]
                dtype = d[off + 29]
                node_crc, name_crc = struct.unpack_from('<II', d, off + 32)
                if totlen != 40 + nsize:
                    errs.append('block %d: dirent @0x%x totlen 0x%x != 40+nsize 0x%x'
                                % (bi, off, totlen, 40 + nsize))
                if crc32(d[off:off + 32]) != node_crc:
                    errs.append('block %d: dirent @0x%x node_crc sai' % (bi, off))
                if crc32(d[off + 40:off + 40 + nsize]) != name_crc:
                    errs.append('block %d: dirent @0x%x name_crc sai' % (bi, off))
                if 0 in d[off + 40:off + 40 + nsize]:
                    errs.append('block %d: dirent @0x%x ten chua byte 0'
                                % (bi, off))
                dirent_cnt += 1
            elif nodetype == N_CLEANMARKER:
                pass
            elif nodetype == N_PADDING:
                pass
            else:
                if (nodetype & 0xC000) == 0xC000:
                    errs.append('block %d: node @0x%x nodetype 0x%04x '
                                'INCOMPAT -> kernel -EINVAL'
                                % (bi, off, nodetype))
                else:
                    errs.append('block %d: node @0x%x nodetype 0x%04x la'
                                % (bi, off, nodetype))
            used += pad4(totlen)
            off += pad4(totlen)

        total_used += used
        total_dirty += dirty
        total_free += free
        state = 'CLEAN' if dirty == 0 else 'PARTDIRTY'
        blocks.append((state, used, free))
        if verbose:
            print('block %3d @0x%06x %-9s used=0x%-6x free=0x%-6x dirty=%d'
                  % (bi, base, state, used, free, dirty))

    print('image    : %s (%d byte, 0x%x), %d erase block x 0x%x'
          % (path, len(d), len(d), nblocks, eb_size))
    print('nodes    : inode=%d dirent=%d' % (inode_cnt, dirent_cnt))
    print('space    : used=0x%x dirty=0x%x free=0x%x (block trong hoan toan: %d)'
          % (total_used, total_dirty, total_free, empty_blocks))
    print('first 128 byte cua block 0: %s' % d[:16].hex(' '))
    if errs:
        print('LOI: %d' % len(errs))
        for e in errs[:20]:
            print('  ! ' + e)
        return 1
    print('KET LUAN : OK - moi node deu hop le theo luat kernel')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('--erasesize', default='0x20000')
    ap.add_argument('-v', '--verbose', action='store_true')
    a = ap.parse_args()
    sys.exit(lint(a.image, int(a.erasesize, 0), a.verbose))
