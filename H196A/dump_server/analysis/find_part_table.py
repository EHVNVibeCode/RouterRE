#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
names = [b"Whole flash", b"Bootloader", b"tag", b"wifi", b"usercfg", b"defcfg",
         b"kernel1", b"kernel2", b"rootfs", b"other"]
for s in names:
    hits = []
    i = 0
    while True:
        i = d.find(s, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print("%-14s count=%d %s" % (s.decode(), len(hits), [hex(x) for x in hits[:20]]))

# uImage header
print("\n=== uImage header @0x700020 ===")
h = d[0x700020:0x700020 + 64]
print(h.hex(" "))
print("magic", h[:4].hex(), "dsz", int.from_bytes(h[12:16], 'big'),
      "load", hex(int.from_bytes(h[16:20], 'big')), "comp", h[24])
