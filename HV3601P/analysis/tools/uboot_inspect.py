import os, struct, math, collections

R = r"Z:\VMShare\Router"
paths = {
 "mtd1_Bootloader": os.path.join(R, "router_live", "mtd1_Bootloader.bin"),
 "mtd2_tag":        os.path.join(R, "router_live", "mtd2_tag.bin"),
}
for name, p in paths.items():
    d = open(p, "rb").read()
    print("="*70)
    print(name, p, "len", len(d), hex(len(d)))
    print("head:", d[:64].hex(' '))
    # entropy blocks
    nz = sum(1 for b in d if b != 0xff)
    print("non-FF bytes:", nz, "/", len(d))
    # entropy per 64K
    for off in range(0, len(d), 0x10000):
        blk = d[off:off+0x10000]
        cnt = collections.Counter(blk)
        ent = -sum(c/len(blk)*math.log2(c/len(blk)) for c in cnt.values())
        print("  %08x ent=%.2f" % (off, ent))
    # find runs of non-FF
    print("--- non-FF regions (>=16 bytes) ---")
    i = 0
    while i < len(d):
        if d[i] != 0xff:
            j = i
            while j < len(d) and not all(b == 0xff for b in d[j:j+16]):
                j += 16
            if j - i >= 16:
                print("  region %08x..%08x (%d bytes)" % (i, j, j-i))
            i = j
        else:
            i += 1

d1 = open(paths["mtd1_Bootloader"], "rb").read()
print("="*70)
print("strings in mtd1 (len>=6)")
import re
for m in re.finditer(rb"[ -~]{6,}", d1):
    s = m.group().decode('latin1')
    print("  %08x  %s" % (m.start(), s))
