#!/usr/bin/env python3
import struct
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
STR_OFF = 0x50CC68
ptr = struct.pack("<I", LOAD + STR_OFF)
hits = []
i = 0
while True:
    i = k.find(ptr, i)
    if i < 0: break
    hits.append(i); i += 1
print("ptr 0xC0514C68 hits:", [hex(x) for x in hits])
for h in hits:
    print("\n=== around %#x ===" % h)
    for off in range(h - 64, h + 128, 16):
        if off < 0: continue
        ch = k[off:off + 16]
        print("%06x %s |%s|" % (off, ch.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in ch)))
