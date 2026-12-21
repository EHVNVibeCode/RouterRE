#!/usr/bin/env python3
import struct
import zlib
BASE = r"Z:\VMShare\Router\H196A\\"
a = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
b = open(BASE + "dump_server\\kernel_with_storage.bin", "rb").read()
d = [i for i in range(len(a)) if a[i] != b[i]]
print("total diffs", len(d))
# cluster
clusters = []
if d:
    s = p = d[0]
    for x in d[1:]:
        if x - p > 0x1000:
            clusters.append((s, p)); s = x
        p = x
    clusters.append((s, p))
for s, e in clusters[:30]:
    print("  %08x..%08x len=%#x" % (s, e, e - s + 1))
# header CRC sanity
img = b[0x700020:0x700020 + 0x40 + 0x301C86]
dat = img[0x40:]
print("dcrc ok", struct.unpack_from(">I", img, 0x18)[0] == zlib.crc32(dat) & 0xFFFFFFFF)
hd = bytearray(img[0:0x40]); struct.pack_into(">I", hd, 4, 0)
print("hcrc ok", struct.unpack_from(">I", img, 4)[0] == zlib.crc32(bytes(hd)) & 0xFFFFFFFF)
print("kernel CRC field", hex(struct.unpack_from("<I", b, 0x196003C)[0]))
# extract mtd6 content for writing
m = b[0x700000:0x890000]
assert len(m) == 0x320000
open(BASE + "dump_server\\mtd6_new.bin", "wb").write(m)
print("wrote mtd6_new.bin", len(m))
