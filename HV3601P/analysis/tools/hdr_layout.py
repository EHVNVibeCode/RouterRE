import os, struct, math, collections
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
full = open(os.path.join(R, "dumps_programmer", "new_dump.bin"), "rb").read()
hA = full[0x1AA0000:0x1AA0000+0x200]
hB = full[0x38A0000:0x38A0000+0x200]
print("full header A vs B diff:", [(hex(i), hA[i], hB[i]) for i in range(0x200) if hA[i]!=hB[i]])
print()
def dump(name, h):
    print("==== %s ====" % name)
    for i in range(0, 0x200, 16):
        seg = h[i:i+16]
        print("  %04x  %-47s  %s" % (i, seg.hex(' '),
              ''.join(chr(c) if 32<=c<127 else '.' for c in seg)))
dump("header B", hB)
print()
def ent(b):
    if not b: return 0
    c = collections.Counter(b); n=len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
for name,h in [("A",hA),("B",hB)]:
    print(name, " ".join("0x%02x-0x%02x:%.2f" % (o, o+0x20, ent(h[o:o+0x20])) for o in range(0,0x200,0x20)))
# compare with patched header B
pB = open(os.path.join(OUT,"payload_hdrB_full.bin"),"rb").read()[:0x200]
print()
print("patched vs orig B:", [(hex(i), hB[i], pB[i]) for i in range(0x200) if hB[i]!=pB[i]])
