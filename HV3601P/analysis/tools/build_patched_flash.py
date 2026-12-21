#!/usr/bin/env python3
"""
build_patched_flash.py - dong goi firmware da vá.

Tao ra:
  out/mtd8_rootfs_patched.bin : anh JFFS2 rootfs (0x1040000) co them dong
                                ::once:/bin/sh /usercfg/boot.sh trong /etc/inittab
  out/full_flash_patched.bin  : anh full-flash 128MB (data area) ghep tu cac
                                partition dump that tren may, thay mtd8 bang ban da va

Dung:
  python build_patched_flash.py
"""
import os, sys, hashlib

BASE = r'Z:\VMShare\Router'
LIVE = os.path.join(BASE, 'router_live')
OUT = os.path.join(BASE, 'analysis', 'out')
sys.path.insert(0, os.path.join(BASE, 'analysis', 'tools'))

from jffs2_patch import make_node, scan_nodes, crc32  # noqa
import struct

# offset/size that tren thiet bi (tu /sys/class/mtd/mtdN)
LAYOUT = [
    ('mtd1_Bootloader', 0x000000, 0x100000),
    ('mtd2_tag',        0x100000, 0x100000),
    ('mtd3_wifi',       0x200000, 0x100000),
    ('mtd4_usercfg',    0x300000, 0x200000),
    ('mtd5_defcfg',     0x500000, 0x200000),
    ('mtd6_kernel1',    0x700000, 0x360000),
    ('mtd8_rootfs',     0xA60000, 0x1040000),
    ('mtd7_kernel2',    0x2500000, 0x360000),
    ('mtd11_other',     0x4300000, 0x200000),
    ('mtd9_cuInformbin', 0x6F00000, 0x500000),
    ('mtd10_cuInformconf', 0x7900000, 0x100000),
]
FLASH_SIZE = 0x8000000

INITTAB_EXTRA = b'::once:/bin/sh /usercfg/boot.sh\n'


def find_inode(d, nodes, target):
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

    def walk(pino, rel):
        for (p, n), (ver, ino) in dirents.items():
            if p != pino:
                continue
            path = (rel + '/' + n).lstrip('/')
            if path == target.strip('/'):
                return ino
            r = walk(ino, path)
            if r:
                return r
        return None
    return walk(1, '')


def patch_rootfs(src_bytes, log):
    d = bytearray(src_bytes)
    nodes = scan_nodes(d, 0, len(d))
    ino = find_inode(d, nodes, 'etc/inittab')
    assert ino, 'khong tim thay /etc/inittab'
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

    # noi dung inittab hien tai (node version cao nhat)
    off, totlen, f = last
    csize, dsize, compr = f[10], f[11], f[12]
    assert compr == 0, 'inittab dang nen, khong ho tro'
    cur = bytes(d[off + 68:off + 68 + csize])
    assert len(cur) == dsize
    new = cur + INITTAB_EXTRA

    # vi tri dat node: ngay sau node cuoi cung trong erase block cuoi
    last_end = max(o + t for o, t, _ in [(n[0], n[2], None) for n in nodes])
    woff = (last_end + 3) & ~3
    node = make_node(ino, ver, mode, uid, gid, new, isize=len(new),
                     atime=atime, mtime=mtime, ctime=ctime)
    node += b'\x00' * ((4 - len(node) % 4) % 4)
    assert all(b == 0xFF for b in d[woff:woff + len(node)]), 'vung dich khong trong'
    d[woff:woff + len(node)] = node
    log.append('  inittab ino=%d ver=%d -> ver=%d, node %d byte @0x%x' % (ino, ver - 1, ver, len(node), woff))
    log.append('  inittab moi: %r' % new)
    return bytes(d), woff


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--rootfs', default=None,
                    help='image rootfs da dung san (vd mtd8_rootfs_repack.bin); '
                         'bo trong = tu va /etc/inittab bang cach append node')
    ap.add_argument('--prefix', default='patched',
                    help='tien to ten file output (mac dinh: patched)')
    args = ap.parse_args()

    os.makedirs(OUT, exist_ok=True)
    log = []
    dumps = {}
    for name, off, size in LAYOUT:
        p = os.path.join(LIVE, name + '.bin')
        data = open(p, 'rb').read()
        assert len(data) == size, '%s size 0x%x != 0x%x' % (name, len(data), size)
        dumps[name] = data
    log.append('doc %d partition dump, tong %d byte' % (len(dumps), sum(len(v) for v in dumps.values())))

    if args.rootfs:
        patched = open(args.rootfs, 'rb').read()
        assert len(patched) == 0x1040000, 'rootfs size 0x%x != 0x1040000' % len(patched)
        log.append('dung rootfs co san: %s (%d byte)' % (args.rootfs, len(patched)))
    else:
        patched, woff = patch_rootfs(dumps['mtd8_rootfs'], log)
    p8 = os.path.join(OUT, 'mtd8_rootfs_%s.bin' % args.prefix)
    if args.rootfs and os.path.abspath(p8) == os.path.abspath(args.rootfs):
        log.append('rootfs nguon trung ten output -> khong ghi de: %s '
                   '(sha256=%s)' % (p8, hashlib.sha256(patched).hexdigest()))
    else:
        open(p8, 'wb').write(patched)
        log.append('ghi %s (%d byte, sha256=%s)'
                   % (p8, len(patched), hashlib.sha256(patched).hexdigest()[:32]))

    img = bytearray(b'\xff' * FLASH_SIZE)
    for name, off, size in LAYOUT:
        blob = patched if name == 'mtd8_rootfs' else dumps[name]
        img[off:off + size] = blob
    pfull = os.path.join(OUT, 'full_flash_%s.bin' % args.prefix)
    open(pfull, 'wb').write(img)
    log.append('ghi %s (%d byte, sha256=%s)' % (pfull, len(img), hashlib.sha256(bytes(img)).hexdigest()[:32]))

    # kiem tra lai: tung vung phai khop
    chk = open(pfull, 'rb').read()
    for name, off, size in LAYOUT:
        want = patched if name == 'mtd8_rootfs' else dumps[name]
        assert chk[off:off + size] == want, 'mismatch %s' % name
    log.append('verify: 11/11 vung khop voi nguon')

    txt = '\n'.join(log)
    open(os.path.join(OUT, 'build_log_%s.txt' % args.prefix), 'w',
         encoding='utf-8', newline='\n').write(txt + '\n')
    print(txt)


if __name__ == '__main__':
    main()
