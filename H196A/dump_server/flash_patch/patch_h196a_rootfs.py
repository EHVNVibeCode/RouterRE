#!/usr/bin/env python3
"""Them dong boot hook vao /etc/inittab trong anh rootfs da giai ma cua H196A."""
import struct
import sys

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\analysis\tools")
from jffs2_patch import scan_nodes, make_node, crc32  # noqa

SRC = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd8_decrypted.bin"
DST = r"Z:\VMShare\Router\H196A\H196A_live_mtd8_inittab_patched.bin"
EXTRA = b"::once:/bin/sh /defcfg/boot.sh\n"

d = bytearray(open(SRC, "rb").read())
print("image len", len(d))
nodes = scan_nodes(d, 0, len(d))
print("jffs2 nodes", len(nodes))

dirents = {}
for off, nt, totlen in nodes:
    if nt == 1:
        pino, version, ino, mctime = struct.unpack_from("<IIII", d, off + 12)
        nsize = d[off + 28]
        name = d[off + 40:off + 40 + nsize].decode("latin1")
        if ino:
            k = (pino, name)
            if k not in dirents or version > dirents[k][0]:
                dirents[k] = (version, ino)


def find(pino, rel):
    for (p, n), (ver, ino) in dirents.items():
        if p != pino:
            continue
        path = (rel + "/" + n).lstrip("/")
        if path == "etc/inittab":
            return ino
        r = find(ino, path)
        if r:
            return r
    return None


ino = find(1, "")
print("inittab ino", ino)
assert ino

recs = []
for off, nt, totlen in nodes:
    if nt == 2:
        f = struct.unpack_from("<IIIHHIIIIIIIBBH", d, off + 12)
        if f[0] == ino:
            recs.append((off, totlen, f))
print("inittab inode nodes", len(recs))
last = max(recs, key=lambda x: x[2][1])
off, totlen, f = last
mode, uid, gid = f[2], f[3], f[4]
atime, mtime, ctime = f[6], f[7], f[8]
csize, dsize, compr = f[10], f[11], f[12]
print("last off=%#x totlen=%d ver=%d csize=%d dsize=%d compr=%d" %
      (off, totlen, f[1], csize, dsize, compr))
assert compr == 0
cur = bytes(d[off + 68:off + 68 + csize])
print("current inittab:", repr(cur))
new = cur + EXTRA
ver = max(x[2][1] for x in recs) + 1

node = make_node(ino, ver, mode, uid, gid, new, isize=len(new),
                 atime=atime, mtime=mtime, ctime=ctime)
node += b"\x00" * ((4 - len(node) % 4) % 4)
last_end = max(o + t for o, t, _ in nodes)
# find a contiguous 0xFF run >= len(node), aligned 4
runs = []
start = None
for i in range(len(d) + 1):
    isff = i < len(d) and d[i] == 0xFF
    if isff and start is None:
        start = i
    elif not isff and start is not None:
        runs.append((start, i - start))
        start = None
runs.sort(key=lambda r: r[1], reverse=True)
print("top FF runs:", [(hex(a), l) for a, l in runs[:8]])
woff = None
for a, l in runs:
    cand = (a + 3) & ~3
    if cand + len(node) <= a + l:
        woff = cand
        break
assert woff is not None, "no suitable FF run"
print("write node %d bytes @%#x (last_end=%#x)" % (len(node), woff, last_end))
assert all(b == 0xFF for b in d[woff:woff + len(node)]), "destination not FF"
d[woff:woff + len(node)] = node
open(DST, "wb").write(d)
print("wrote", DST)
print("new inittab:", repr(new))
