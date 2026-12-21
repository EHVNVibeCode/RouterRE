#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
for label, base in [("A", 0x1960000), ("B", 0x3260000)]:
    print("=== header", label, "===")
    h = d[base:base + 0x220]
    for off in range(0x00, 0x220, 16):
        chunk = h[off:off + 16]
        print("%04x  %s  |%s|" % (off, chunk.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
