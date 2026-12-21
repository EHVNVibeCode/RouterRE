#!/usr/bin/env python3
import zlib
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
k = d[0x700000:0xA20000]
for s in [b"mtdparts", b"cmdlinepart", b"phy_partition", b"mtd_partitions", b"add_mtd_partitions"]:
    print(s, [hex(0x700000 + i) for i in [k.find(s)] if i >= 0])

targets = [0x2F886353, 0x5363882F]
starts = [0x700000, 0x700020, 0x700200, 0x700234, 0xA20000, 0x1960000]
ends = [0x700234, 0x700020 + 0x31FDCC, 0x700000 + 0x31FDCC, 0xA20000, 0x1960000]
for tgt in targets:
    hits = []
    for s in starts:
        for e in ends:
            if e <= s:
                continue
            if (zlib.crc32(d[s:e]) & 0xFFFFFFFF) == tgt:
                hits.append((hex(s), hex(e)))
    print("crc target %08x hits %s" % (tgt, hits))
