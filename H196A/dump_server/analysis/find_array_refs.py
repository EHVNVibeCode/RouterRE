#!/usr/bin/env python3
import struct
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
arr = LOAD + 0x436750
for val, lbl in [(arr, "array_base"), (arr + 9 * 32, "array_end"), (LOAD + 0x50CC68, "str_base")]:
    ptr = struct.pack("<I", val)
    hits = []
    i = 0
    while True:
        i = k.find(ptr, i)
        if i < 0: break
        hits.append(i); i += 1
    print(lbl, hex(val), "->", [hex(x) for x in hits])
    for h in hits[:6]:
        print("   near:", k[h - 16:h + 20].hex(" "))
