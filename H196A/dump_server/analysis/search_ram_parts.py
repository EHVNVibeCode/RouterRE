#!/usr/bin/env python3
import re
d = open(r"Z:\VMShare\Router\H196A\dump_server\kernelram.bin", "rb").read()
print("len", hex(len(d)))
low = d.lower()
for s in [b"usercfg", b"defcfg", b"whole flash", b"bootloader", b"kernel1", b"kernel2", b"rootfs"]:
    hits = []
    i = 0
    while True:
        i = low.find(s, i)
        if i < 0: break
        hits.append(0x40000000 + i); i += 1
    print("%-12s count=%d %s" % (s.decode(), len(hits), [hex(x) for x in hits[:20]]))
