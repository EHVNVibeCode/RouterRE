import os, struct, re

R = r"Z:\VMShare\Router"
full = open(os.path.join(R, "dumps_programmer", "new_dump.bin"), "rb").read()
BLK = 0x20000

parts = [
    ("mtd1  Bootloader", 0x000000, 0x100000),
    ("mtd2  tag",        0x100000, 0x100000),
    ("mtd3  wifi",       0x200000, 0x100000),
    ("mtd4  usercfg",    0x300000, 0x200000),
    ("mtd5  defcfg",     0x500000, 0x200000),
    ("A kernel",         0x700000, 0x360000),
    ("A rootfs",         0xA60000, 0x1040000),
    ("A header blk",     0x1AA0000, 0x20000),
    ("GAP A",            0x1AC0000, 0x2500000 - 0x1AC0000),
    ("B kernel",         0x2500000, 0x360000),
    ("B rootfs",         0x2860000, 0x1040000),
    ("B header blk",     0x38A0000, 0x20000),
    ("GAP B",            0x38C0000, 0x4300000 - 0x38C0000),
    ("mtd9  cuInformbin",0x4300000, 0x500000),
    ("mtd10 cuInformconf",0x4800000, 0x100000),
    ("mtd11 other",      0x4900000, 0x200000),
    ("TAIL",             0x4B00000, 0x8000000 - 0x4B00000),
]

print("== partition map + free (all-0xFF) in each ==")
for name, off, size in parts:
    region = full[off:off + size]
    nblk = size // BLK
    free = 0
    used = 0
    for i in range(nblk):
        b = region[i * BLK:(i + 1) * BLK]
        if all(x == 0xff for x in b):
            free += BLK
        else:
            used += BLK
    rem = size - nblk * BLK
    print("%-20s off=0x%08X size=0x%08X  free=0x%08X  used=0x%08X%s"
          % (name, off, size, free, used,
             ("  (rem 0x%X)" % rem) if rem else ""))

print()
print("== contiguous all-FF ranges >= 0x20000 ==")
i = 0
runs = []
while i < len(full):
    if all(x == 0xff for x in full[i:i + BLK]):
        j = i
        while j < len(full) and all(x == 0xff for x in full[j:j + BLK]):
            j += BLK
        if j - i >= BLK:
            runs.append((i, j))
        i = j
    else:
        i += BLK
total_free = 0
for a, b in runs:
    total_free += b - a
    print("  0x%08X .. 0x%08X  size=0x%X (%.2f MB)" % (a, b, b - a, (b - a) / 1048576.0))
print("total all-FF blocks: 0x%X (%.2f MB) / 0x%X" % (total_free, total_free / 1048576.0, len(full)))

print()
print("== non-FF summary per 128K block for GAPs / TAIL / mtd11 ==")
for name, off, size in [("GAP A", 0x1AC0000, 0x2500000 - 0x1AC0000),
                        ("GAP B", 0x38C0000, 0x4300000 - 0x38C0000),
                        ("mtd11", 0x4900000, 0x200000),
                        ("TAIL",  0x4B00000, 0x8000000 - 0x4B00000)]:
    print("--", name)
    for i in range(size // BLK):
        b = full[off + i * BLK: off + (i + 1) * BLK]
        nz = sum(1 for x in b if x != 0xff)
        if nz:
            print("   blk %3d off=0x%08X non-FF=%d" % (i, off + i * BLK, nz))
