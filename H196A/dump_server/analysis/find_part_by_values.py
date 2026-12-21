#!/usr/bin/env python3
import struct
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
# kernel image region (bank A bank B)
regions = [("kA", 0x700000, 0xA20000), ("kB", 0x2000000, 0x2320000)]
# distinctive (offset,size) pairs from /proc/mtd
pairs = {
    "mtd4": (0x00300000, 0x00200000),
    "mtd5": (0x00500000, 0x00200000),
    "mtd6": (0x00700000, 0x00320000),
    "mtd7": (0x02000000, 0x00320000),
    "mtd8": (0x00A20000, 0x00F40000),
    "mtd1": (0x00000000, 0x00100000),
    "mtd0": (0x00000000, 0x08000000),
}
for rn, s, e in regions:
    blob = d[s:e]
    print("=== region", rn, "===")
    for name, (off, sz) in pairs.items():
        pat = struct.pack("<II", off, sz)
        hits = []
        i = 0
        while True:
            i = blob.find(pat, i)
            if i < 0: break
            hits.append(s + i); i += 1
        if hits:
            print(" %-5s off=%#x size=%#x -> %s" % (name, off, sz, [hex(x) for x in hits[:10]]))
    # also size only, 0x00F40000 is distinctive
    for val, lbl in [(0x00F40000, "rootfs_sz"), (0x00320000, "kern_sz"), (0x08000000, "whole_sz")]:
        pat = struct.pack("<I", val)
        hits = []
        i = 0
        while True:
            i = blob.find(pat, i)
            if i < 0: break
            hits.append(s + i); i += 1
        print(" %-10s %#x count=%d %s" % (lbl, val, len(hits), [hex(x) for x in hits[:20]]))
