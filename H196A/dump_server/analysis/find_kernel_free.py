#!/usr/bin/env python3
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
need = 400
runs = []
i = 0
while i < len(k):
    if k[i] == 0:
        j = i
        while j < len(k) and k[j] == 0: j += 1
        if j - i >= need:
            runs.append((i, j - i))
        i = j
    else:
        i += 1
print("zero runs >= %d: %d" % (need, len(runs)))
for off, ln in runs[:40]:
    print("  off %#x len %#x virt %#x" % (off, ln, 0xC0008000 + off))
