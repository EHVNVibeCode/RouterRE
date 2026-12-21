#!/usr/bin/env python3
"""
jffs2_pack.py - Dong goi lai (repack) mot image JFFS2 hoan chinh tu mot image
JFFS2 khac, giu nguyen cay thu muc/metadata va cho phep thay noi dung file.

Khac voi jffs2_patch.py (chi append 1 node vao vung trong), script nay tao ra
mot image MOI: moi inode/dirent duoc ghi lai tu dau, erase block duoc sap xep
lai, du lieu duoc nen zlib. Nho vay image sach (khong con node cu/rac) va co
them nhieu vung trong o cuoi.

Dinh dang node (da kiem chung tren image that cua HV3601P):
  inode  : magic 0x1985 | nodetype 0xE002 | header 68 byte
  dirent : magic 0x1985 | nodetype 0xE001 | header 40 byte + name
  nodetype = JFFS2_FEATURE_INCOMPAT(0xC000) | JFFS2_NODE_ACCURATE(0x2000) | N
  Kernel (fs/jffs2/scan.c) so sanh CHINH XAC gia tri nay.

Dung:
  python jffs2_pack.py <src_image> <out_image> [--size 0x1040000]
                       [--set path=file]... [--hook] [--cleanmarkers]
                       [--no-verify]

  --set etc/inittab=newfile.bin   thay noi dung file (theo duong dan trong rootfs)
  --hook                          tu dong them dong
                                  '::once:/bin/sh /usercfg/boot.sh'
                                  vao cuoi /etc/inittab
  --cleanmarkers                  ghi them node CLEANMARKER (0x2003) o dau moi
                                  erase block co du lieu
"""
import os
import sys
import zlib
import struct
import binascii
import argparse

EB_SIZE = 0x20000          # erasesize cua NAND tren HV3601P
CHUNK = 4096               # kich thuoc 1 data node (giong image goc)
MAGIC = 0x1985
NODETYPE_DIRENT = 0xE001
NODETYPE_INODE = 0xE002
NODETYPE_CLEANMARKER = 0x2003

DT_FIFO = 1
DT_CHR = 2
DT_DIR = 4
DT_BLK = 6
DT_REG = 8
DT_LNK = 10
DT_SOCK = 12


def crc32(b):
    """CRC32 bien the JFFS2/ZTE (init/xor 0xffffffff)."""
    return ((binascii.crc32(b, 0xffffffff) & 0xffffffff) ^ 0xffffffff)


# --------------------------------------------------------------------------
# CRC / node builders
# --------------------------------------------------------------------------
def make_inode_node(ino, version, mode, uid, gid, isize, atime, mtime, ctime,
                    offset, payload, dsize, compr, flags=0):
    """Tra ve bytes cua jffs2_raw_inode (68 byte header + payload)."""
    csize = len(payload)
    totlen = 68 + csize
    h = bytearray(68)
    struct.pack_into('<H', h, 0, MAGIC)
    struct.pack_into('<H', h, 2, NODETYPE_INODE)
    struct.pack_into('<I', h, 4, totlen)
    struct.pack_into('<I', h, 8, 0)              # hdr_crc
    struct.pack_into('<I', h, 12, ino)
    struct.pack_into('<I', h, 16, version)
    struct.pack_into('<I', h, 20, mode)
    struct.pack_into('<H', h, 24, uid)
    struct.pack_into('<H', h, 26, gid)
    struct.pack_into('<I', h, 28, isize)
    struct.pack_into('<I', h, 32, atime)
    struct.pack_into('<I', h, 36, mtime)
    struct.pack_into('<I', h, 40, ctime)
    struct.pack_into('<I', h, 44, offset)
    struct.pack_into('<I', h, 48, csize)
    struct.pack_into('<I', h, 52, dsize)
    h[56] = compr & 0xff
    h[57] = compr & 0xff                          # usercompr
    struct.pack_into('<H', h, 58, flags)
    struct.pack_into('<I', h, 60, crc32(payload))  # data_crc
    struct.pack_into('<I', h, 8, crc32(bytes(h[:8])))    # hdr_crc
    struct.pack_into('<I', h, 64, crc32(bytes(h[:60])))  # node_crc
    return bytes(h) + bytes(payload)


def make_dirent_node(pino, version, ino, mctime, dtype, name):
    """Tra ve bytes cua jffs2_raw_dirent (40 byte header + name)."""
    nb = name.encode('latin1') if isinstance(name, str) else name
    totlen = 40 + len(nb)
    h = bytearray(40)
    struct.pack_into('<H', h, 0, MAGIC)
    struct.pack_into('<H', h, 2, NODETYPE_DIRENT)
    struct.pack_into('<I', h, 4, totlen)
    struct.pack_into('<I', h, 8, 0)              # hdr_crc
    struct.pack_into('<I', h, 12, pino)
    struct.pack_into('<I', h, 16, version)
    struct.pack_into('<I', h, 20, ino)
    struct.pack_into('<I', h, 24, mctime)
    h[28] = len(nb)
    h[29] = dtype
    h[30] = 0
    h[31] = 0
    struct.pack_into('<I', h, 32, 0)             # node_crc
    struct.pack_into('<I', h, 36, crc32(nb))     # name_crc
    struct.pack_into('<I', h, 8, crc32(bytes(h[:8])))
    struct.pack_into('<I', h, 32, crc32(bytes(h[:32])))
    return bytes(h) + nb


def make_cleanmarker_node():
    """jffs2_unknown_node 12 byte, nodetype 0x2003, totlen 12."""
    h = bytearray(12)
    struct.pack_into('<H', h, 0, MAGIC)
    struct.pack_into('<H', h, 2, NODETYPE_CLEANMARKER)
    struct.pack_into('<I', h, 4, 12)
    struct.pack_into('<I', h, 8, crc32(bytes(h[:8])))
    return bytes(h)


# --------------------------------------------------------------------------
# Doc image nguon
# --------------------------------------------------------------------------
def scan_nodes(d, start=0, end=None):
    """Quet cac node co hdr_crc hop le. Tra ve (off, nodetype, totlen)."""
    if end is None:
        end = len(d)
    nodes = []
    off = start
    while off < end - 12:
        if d[off] == 0x85 and d[off + 1] == 0x19:
            nodetype, totlen, hcrc = struct.unpack_from('<HII', d, off + 2)
            if 12 <= totlen <= 0x400000 and off + totlen <= end:
                if crc32(d[off:off + 8]) == hcrc:
                    nodes.append((off, nodetype, totlen))
                    off += (totlen + 3) & ~3
                    continue
        off += 4
    return nodes


def decompress(compr, data, dsize):
    if compr in (0, 4):
        return bytes(data)
    if compr == 1:
        return b'\x00' * dsize
    if compr == 6:
        return zlib.decompress(bytes(data))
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
    if compr == 8:
        import lzma
        filt = lzma._decode_filter_properties(lzma.FILTER_LZMA1, bytes(data[:5]))
        return lzma.decompress(bytes(data[5:]), format=lzma.FORMAT_RAW,
                               filters=[filt])
    if compr == 7:
        from lzallright import LZOCompressor
        try:
            return LZOCompressor.decompress(bytes(data), dsize)
        except TypeError:
            return LZOCompressor().decompress(bytes(data), dsize)
    raise RuntimeError('compr khong ho tro: %d' % compr)


class Inode(object):
    def __init__(self, ino):
        self.ino = ino
        self.mode = 0
        self.uid = 0
        self.gid = 0
        self.isize = 0
        self.atime = 0
        self.mtime = 0
        self.ctime = 0
        self.flags = 0
        self.pages = {}          # offset -> (version, compr, data, dsize)
        self.data = b''          # noi dung da giai nen (file/symlink/device)

    def materialize(self, extra_pages=None):
        pages = dict(self.pages)
        if extra_pages:
            for k, v in extra_pages.items():
                if k not in pages or v[0] > pages[k][0]:
                    pages[k] = v
        buf = bytearray(self.isize)
        for offset, (ver, compr, payload, dsize) in sorted(pages.items()):
            raw = decompress(compr, payload, dsize)
            if offset + len(raw) > len(buf):
                buf.extend(b'\x00' * (offset + len(raw) - len(buf)))
            buf[offset:offset + len(raw)] = raw
        self.data = bytes(buf)
        return self.data


def load_image(path):
    d = open(path, 'rb').read()
    nodes = scan_nodes(d, 0, len(d))
    dirents = {}     # (pino, name) -> (version, ino, dtype, mctime)
    inodes = {}      # ino -> Inode
    for off, nt, totlen in nodes:
        if nt == NODETYPE_DIRENT:
            pino, version, ino, mctime = struct.unpack_from('<IIII', d, off + 12)
            nsize = d[off + 28]
            dtype = d[off + 29]
            name = bytes(d[off + 40:off + 40 + nsize]).decode('latin1')
            if ino == 0:
                continue
            key = (pino, name)
            if key not in dirents or version > dirents[key][0]:
                dirents[key] = (version, ino, dtype, mctime)
        elif nt == NODETYPE_INODE:
            (ino, version, mode, uid, gid, isize, atime, mtime, ctime,
             offset, csize, dsize, compr, usercompr, flags) = struct.unpack_from(
                '<IIIHHIIIIIIIBBH', d, off + 12)
            rec = inodes.get(ino)
            if rec is None:
                rec = inodes[ino] = Inode(ino)
            rec.mode = mode
            rec.uid = uid
            rec.gid = gid
            rec.isize = max(rec.isize, isize)
            rec.atime = atime
            rec.mtime = mtime
            rec.ctime = ctime
            rec.flags = flags
            payload = d[off + 68:off + 68 + csize]
            if offset not in rec.pages or version > rec.pages[offset][0]:
                rec.pages[offset] = (version, compr, payload, dsize)
    for rec in inodes.values():
        rec.materialize()
    return d, nodes, dirents, inodes


def build_tree(dirents):
    """pino -> [(name, ino, dtype, mctime)] da sap xep."""
    tree = {}
    for (pino, name), (ver, ino, dtype, mctime) in dirents.items():
        tree.setdefault(pino, []).append((name, ino, dtype, mctime, ver))
    for v in tree.values():
        v.sort(key=lambda x: x[0])
    return tree


# --------------------------------------------------------------------------
# Ghi image
# --------------------------------------------------------------------------
class Writer(object):
    def __init__(self, size, eb_size=EB_SIZE):
        self.buf = bytearray(b'\xff' * size)
        self.size = size
        self.eb = eb_size
        self.pos = 0
        self.max_used = 0
        self.used = 0

    def room(self):
        end = (self.pos // self.eb + 1) * self.eb
        return end - self.pos

    def align_block(self):
        self.pos = (self.pos // self.eb + 1) * self.eb

    def put(self, node):
        n = (len(node) + 3) & ~3
        if n > self.room():
            self.align_block()
        if n > self.eb:
            raise RuntimeError('node %d byte > erase block' % n)
        if self.pos + n > self.size:
            raise RuntimeError('het cho: can 0x%x, con 0x%x'
                               % (n, self.size - self.pos))
        self.buf[self.pos:self.pos + len(node)] = node
        self.pos += n
        self.used += n
        if self.pos > self.max_used:
            self.max_used = self.pos


def pack(src_image, out_image, size, sets=None, hook=False,
         cleanmarkers=False, quiet=False):
    d, nodes, dirents, inodes = load_image(src_image)
    tree = build_tree(dirents)

    # ---- ap dung thay doi noi dung ----
    overrides = {}
    if sets:
        for spec in sets:
            path, fn = spec.split('=', 1)
            overrides[path.strip('/')] = open(fn, 'rb').read()
    if hook:
        cur = overrides.get('etc/inittab')
        if cur is None:
            # lay tu image
            ino = None
            for name, i, dt, mc, ver in tree.get(1, []):
                if name == 'etc':
                    ino = i
                    break
            assert ino, 'khong tim thay /etc'
            for name, i, dt, mc, ver in tree.get(ino, []):
                if name == 'inittab':
                    ino2 = i
                    break
            else:
                raise RuntimeError('khong tim thay /etc/inittab')
            cur = inodes[ino2].materialize()
        line = b'::once:/bin/sh /usercfg/boot.sh\n'
        if line not in cur:
            overrides['etc/inittab'] = cur + line

    # ---- doi chieu duong dan -> ino ----
    path_of = {1: ''}
    stack = [1]
    while stack:
        pino = stack.pop()
        for name, ino, dtype, mctime, ver in tree.get(pino, []):
            p = (path_of[pino] + '/' + name).lstrip('/')
            path_of[ino] = p
            if dtype == DT_DIR:
                stack.append(ino)

    for path in overrides:
        hit = [i for i, p in path_of.items() if p == path]
        if not hit:
            raise RuntimeError('khong co duong dan: %s' % path)
        ino = hit[0]
        rec = inodes[ino]
        rec.data = overrides[path]
        rec.isize = len(rec.data)
        rec.pages = {}

    # ---- ghi image ----
    w = Writer(size)
    cm = make_cleanmarker_node() if cleanmarkers else None

    if cm:
        w.put(cm)

    dirent_version = 0

    def emit_dirents(pino):
        nonlocal dirent_version
        for name, ino, dtype, mctime, ver in tree.get(pino, []):
            w.put(make_dirent_node(pino, dirent_version, ino, mctime,
                                   dtype, name))
            dirent_version += 1

    def emit_inode(rec, dtype):
        if dtype == DT_DIR:
            w.put(make_inode_node(rec.ino, 1, rec.mode, rec.uid, rec.gid, 0,
                                  rec.atime, rec.mtime, rec.ctime, 0,
                                  b'', 0, 0, rec.flags))
            return
        data = rec.data
        if dtype in (DT_CHR, DT_BLK, DT_FIFO, DT_SOCK):
            if not data and rec.pages:
                rec.materialize()
                data = rec.data
            w.put(make_inode_node(rec.ino, 1, rec.mode, rec.uid, rec.gid,
                                  rec.isize, rec.atime, rec.mtime, rec.ctime,
                                  0, data, len(data), 0, rec.flags))
            return
        if dtype == DT_LNK:
            w.put(make_inode_node(rec.ino, 1, rec.mode, rec.uid, rec.gid,
                                  len(data), rec.atime, rec.mtime, rec.ctime,
                                  0, data, len(data), 0, rec.flags))
            return
        # file thuong
        if not data:
            w.put(make_inode_node(rec.ino, 1, rec.mode, rec.uid, rec.gid, 0,
                                  rec.atime, rec.mtime, rec.ctime, 0,
                                  b'', 0, 0, rec.flags))
            return
        ver = 0
        off = 0
        isize = len(data)
        while off < isize:
            room = w.room()
            if room <= 68:
                w.align_block()
                continue
            take = min(CHUNK, isize - off, room - 68)
            chunk = data[off:off + take]
            comp = zlib.compress(chunk, 9)
            if len(comp) < len(chunk):
                payload, compr = comp, 6
            else:
                payload, compr = chunk, 0
            ver += 1
            w.put(make_inode_node(rec.ino, ver, rec.mode, rec.uid, rec.gid,
                                  isize, rec.atime, rec.mtime, rec.ctime,
                                  off, payload, len(chunk), compr,
                                  rec.flags))
            off += len(chunk)

    # thu tu: dirent cua root, roi DFS tung thu muc
    emit_dirents(1)
    # inode cua cac muc con cua root
    for name, ino, dtype, mctime, ver in tree.get(1, []):
        emit_inode(inodes[ino], dtype)

    def walk_dir(pino):
        for name, ino, dtype, mctime, ver in tree.get(pino, []):
            if dtype == DT_DIR:
                emit_dirents(ino)
                for n2, i2, d2, m2, v2 in tree.get(ino, []):
                    emit_inode(inodes[i2], d2)
                walk_dir(ino)

    walk_dir(1)

    img = bytes(w.buf)
    open(out_image, 'wb').write(img)

    if not quiet:
        print('src      : %s' % src_image)
        print('out      : %s (%d byte, 0x%x)' % (out_image, len(img), len(img)))
        print('erase blk: %d x 0x%x' % (len(img) // EB_SIZE, EB_SIZE))
        free = len(img) - w.used
        print('used     : 0x%x (%.1f%%), con trong 0x%x (%.0f KB)'
              % (w.used, 100.0 * w.used / len(img), free, free / 1024.0))
        print('block trong: %d' % (len(img) // EB_SIZE - (w.max_used + EB_SIZE - 1) // EB_SIZE))
        print('nodes    : %d inode / %d dirent'
              % (sum(1 for v in inodes.values()), dirent_version))
    return img, w.used


# --------------------------------------------------------------------------
# Kiem chung: doc lai image vua tao va so sanh voi mo hinh nguon
# --------------------------------------------------------------------------
def verify(src_image, out_image, hook=False, sets=None):
    d0, n0, de0, in0 = load_image(src_image)
    d1, n1, de1, in1 = load_image(out_image)

    # ap dung override len mo hinh nguon de so sanh
    over = {}
    if sets:
        for spec in sets:
            p, fn = spec.split('=', 1)
            over[p.strip('/')] = open(fn, 'rb').read()
    if hook:
        # tim inittab trong nguon
        t0 = build_tree(de0)
        ino_etc = [i for n, i, dt, mc, v in t0[1] if n == 'etc'][0]
        ino_it = [i for n, i, dt, mc, v in t0[ino_etc] if n == 'inittab'][0]
        cur = in0[ino_it].materialize()
        line = b'::once:/bin/sh /usercfg/boot.sh\n'
        if line not in cur:
            over['etc/inittab'] = cur + line

    t0 = build_tree(de0)
    t1 = build_tree(de1)

    def paths(tree, inodes, base=1, prefix=''):
        out = {}
        for name, ino, dtype, mctime, ver in tree.get(base, []):
            p = (prefix + '/' + name).lstrip('/')
            out[p] = (dtype, ino, inodes[ino])
            if dtype == DT_DIR:
                out.update(paths(tree, inodes, ino, p))
        return out

    p0 = paths(t0, in0)
    p1 = paths(t1, in1)
    errs = []
    if set(p0) != set(p1):
        errs.append('tap duong dan khac nhau: thieu=%r thua=%r'
                    % (sorted(set(p0) - set(p1))[:5],
                       sorted(set(p1) - set(p0))[:5]))
    for p in sorted(set(p0) & set(p1)):
        d0_, i0_, r0_ = p0[p]
        d1_, i1_, r1_ = p1[p]
        if d0_ != d1_:
            errs.append('%s: dtype %d != %d' % (p, d0_, d1_))
            continue
        if (r0_.mode, r0_.uid, r0_.gid) != (r1_.mode, r1_.uid, r1_.gid):
            errs.append('%s: mode/uid/gid khac (0%o/%d/%d vs 0%o/%d/%d)'
                        % (p, r0_.mode, r0_.uid, r0_.gid,
                           r1_.mode, r1_.uid, r1_.gid))
        if p not in over and r0_.isize != r1_.isize:
            errs.append('%s: isize khac (%d vs %d)'
                        % (p, r0_.isize, r1_.isize))
        if d0_ == DT_DIR:
            continue
        if p in over:
            want = over[p]
        else:
            want = r0_.materialize()
        got = r1_.materialize()
        if want != got:
            errs.append('%s: noi dung khac (len %d vs %d)'
                        % (p, len(want), len(got)))
    bad = sum(1 for o, nt, tl in n1 if nt not in (NODETYPE_INODE,
                                                  NODETYPE_DIRENT,
                                                  NODETYPE_CLEANMARKER))
    return errs, len(p1), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--size', default='0x1040000')
    ap.add_argument('--set', action='append', default=[])
    ap.add_argument('--hook', action='store_true')
    ap.add_argument('--cleanmarkers', action='store_true')
    ap.add_argument('--no-verify', action='store_true')
    a = ap.parse_args()
    size = int(a.size, 0)
    pack(a.src, a.out, size, a.set, a.hook, a.cleanmarkers)
    if not a.no_verify:
        errs, npaths, bad = verify(a.src, a.out, a.hook, a.set)
        print('verify   : %d duong dan, %d node la, %d loi'
              % (npaths, bad, len(errs)))
        for e in errs[:20]:
            print('  ! ' + e)
        if errs or bad:
            sys.exit(1)
        print('verify   : OK')


if __name__ == '__main__':
    main()
