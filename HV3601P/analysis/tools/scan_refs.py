import os, struct
R = r"Z:\VMShare\Router"
full = open(os.path.join(R,"dumps_programmer","new_dump.bin"),"rb").read()

def find(pat, lo=0, hi=None):
    hi = hi if hi is not None else len(full)
    out=[]; s=lo
    while True:
        i = full.find(pat, s, hi)
        if i<0: break
        out.append(i); s=i+1
    return out

consts = {
 "rootfsCRC_orig 0x5b3f945d": struct.pack("<I",0x5b3f945d),
 "hdrB_CRC 0x5751d412": struct.pack("<I",0x5751d412),
 "hdrA_CRC 0x36faff44": struct.pack("<I",0x36faff44),
 "rootfsCRC_patch 0x2dc027b5": struct.pack("<I",0x2dc027b5),
 "hdrB_CRC_patch 0x4156b8f7": struct.pack("<I",0x4156b8f7),
 "A_base 0x700000": struct.pack("<I",0x700000),
 "B_base 0x2500000": struct.pack("<I",0x2500000),
 "0x4300000": struct.pack("<I",0x4300000),
}
for name,pat in consts.items():
    hits = find(pat)
    print("%-30s count=%d %s" % (name, len(hits), [hex(x) for x in hits[:20]]))

print("\n-- regions 0x0..0x700000 (boot/tag/env/config) --")
for name,pat in consts.items():
    hits = find(pat, 0, 0x700000)
    if hits:
        print("%-30s %s" % (name, [hex(x) for x in hits]))

print("\n-- mtd2 tag full non-FF --")
tag = full[0x100000:0x200000]
# identify used length
used = max(i for i,b in enumerate(tag) if b!=0xff)+1
print("used len", used, hex(used))
print(tag[:used].hex(' '))
