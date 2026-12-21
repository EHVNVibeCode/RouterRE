#!/usr/bin/env python3
"""Offline post-mortem: compare clean backup vs the kernel patch we flashed."""
import struct, zlib

BASE = r"Z:\VMShare\Router\H196A\\"
orig = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
pat  = open(BASE + "dump_server\\kernel_with_storage.bin", "rb").read()

ZIMG = 0x700020
GZ   = 0x706608            # gzip stream start inside uImage
ORIG_GZ_LEN = 0x2F9D1B
GZ_END = GZ + ORIG_GZ_LEN  # 0xA00323
DATA_END = ZIMG + 0x40 + 0x301C86   # 0xA01CE6

print("gzip stream orig: %#x..%#x (len %#x)" % (GZ, GZ_END, ORIG_GZ_LEN))
print("uImage data end:  %#x" % DATA_END)
print("new gzip len:     %#x" % (0x2F98A3))
print()

# 1) non-zero islands in the original padding between gzip end and data end
i = GZ_END
islands = []
while i < DATA_END:
    if orig[i] != 0:
        j = i
        while j < DATA_END and orig[j] != 0:
            j += 1
        if j - i >= 8:
            islands.append((i, j))
        i = j
    else:
        i += 1
print("non-zero islands in orig padding after gzip:")
for a, b in islands:
    z = pat[a:b]
    print("  %#x..%#x len=%#x  patched_zeroed=%s" % (a, b, b - a, all(x == 0 for x in z)))
    print("     orig   :", orig[a:a + 24].hex(" "))
    print("     patched:", z[:24].hex(" "))

# 2) DTB magics in kernel region
for data, lbl in [(orig, "ORIG"), (pat, "PATCHED")]:
    hits = []
    i = 0
    while True:
        i = data.find(b"\xd0\x0d\xfe\xed", i)
        if i < 0:
            break
        if 0x700000 <= i < 0xA20000:
            hits.append(i)
        i += 1
    print("%s DT magic (kernel region): %s" % (lbl, [hex(x) for x in hits]))

# 3) does the uImage DTB region look intact in our patch?
for addr in [0xA00360, 0xA00323 + 0x3D]:
    print("DT @%#x orig=%s patched=%s" % (
        addr, orig[addr:addr + 16].hex(" "), pat[addr:addr + 16].hex(" ")))

# 4) sanity: version-header CRC fields still correct?
print("\nversion hdr +0x3C orig=%08x patched=%08x (want 2f886353)" % (
    struct.unpack_from("<I", orig, 0x196003C)[0],
    struct.unpack_from("<I", pat, 0x196003C)[0]))
