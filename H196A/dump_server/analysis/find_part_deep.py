#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
low = d.lower()
for s in [b"usercfg", b"defcfg", b"whole flash", b"bootloader"]:
    hits = []
    i = 0
    while True:
        i = low.find(s, i)
        if i < 0: break
        hits.append(i); i += 1
    print("ci %-12s count=%d %s" % (s.decode(), len(hits), [hex(x) for x in hits[:15]]))

print("\n=== kernel start @0x700060 ===")
print(d[0x700060:0x7000A0].hex(" "))

print("\n=== FDT magic in kernel image ===")
k = d[0x700060:0xA01CE6]
for magic in [b"\xd0\x0d\xfe\xed", b"\x1f\x8b\x08", b"\x02\x21\x4c\x18"]:
    hits = []
    i = 0
    while True:
        i = k.find(magic, i)
        if i < 0: break
        hits.append(0x700060 + i); i += 1
    print(magic.hex(), [hex(x) for x in hits[:10]])

print("\n=== strings in tag @0x100000 (first 0x2000) ===")
t = d[0x100000:0x102000]
import re
for m in re.finditer(rb"[ -~]{4,}", t):
    print("%06x %s" % (0x100000 + m.start(), m.group().decode('latin1')))
