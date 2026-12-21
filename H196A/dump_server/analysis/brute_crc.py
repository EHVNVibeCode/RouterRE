#!/usr/bin/env python3
import zlib
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
targA = 0xAEE0A2AB
targB = 0x765F0FB5
starts = [0x000000, 0x700000, 0x700020, 0x700084, 0xA20000, 0xA20010,
          0x1960000, 0x1960090, 0x1960100, 0x1960200, 0x03100000]
ends = [0x100000, 0x700000, 0x700020, 0x700084, 0xA20000, 0xB60000,
        0x1960000, 0x1960090, 0x1960100, 0x1960200, 0x2000000,
        0x2000020, 0x2320000, 0x3260000, 0x3280000, 0x03100000, 0x8000000]
found = 0
for s in starts:
    for e in ends:
        if e <= s:
            continue
        c = zlib.crc32(d[s:e]) & 0xFFFFFFFF
        if c in (targA, targB):
            print('MATCH %08x region %#x..%#x' % (c, s, e))
            found += 1
print('done', found)
