import struct, os
OUT = r"Z:\VMShare\Router\analysis\out"
g = open(os.path.join(OUT, "ram_gs_ztebootinfo.bin"), "rb").read()
b = open(os.path.join(OUT, "ram_bootPara.bin"), "rb").read()
p = open(os.path.join(OUT, "ram_pdt_verinfo.bin"), "rb").read()

def u32(d, o): return struct.unpack_from("<I", d, o)[0]
def s32(d, o): return struct.unpack_from("<i", d, o)[0]

print("== gs_ztebootinfo ==")
print("magic:", [hex(u32(g, i)) for i in (0,4,8,12)])
print("verstr:", g[16:48].split(b'\0')[0])
print("+0x30..0x3c:", [hex(u32(g, o)) for o in (0x30,0x34,0x38,0x3c)])
print("+0x50..0x74:", [hex(u32(g, o)) for o in range(0x50,0x78,4)])
print("+0xa0:", hex(u32(g,0xa0)))
print("+0x100..0x10c:", [hex(u32(g,o)) for o in (0x100,0x104,0x108,0x10c)])
print("+0x110..0x118:", [hex(u32(g,o)) for o in (0x110,0x114,0x118)])
print("+0x1a8:", hex(u32(g,0x1a8)))
print("+0x354 embedded header first 0x20:", g[0x354:0x354+0x20].hex(' '))
print("+0x354 embedded header @0x40..0x50:", [hex(u32(g,0x354+o)) for o in (0x40,0x44,0x48,0x4c)])
print("+0x354 embedded header @0x1e0..0x1fc:", [hex(u32(g,0x354+o)) for o in (0x1e0,0x1e4,0x1e8,0x1ec,0x1f0,0x1f4,0x1f8,0x1fc)])

# entry table: grp+0x11c? pdt+268 = gs + 0x11c + 16? verify empirically
# pdt+268 = gs+284 (0x11c) if memcpy dst=pdt+252 src=gs+268 ...
# Actually src was bootPara+268 = gs+268 = 0x10c, dst pdt+252.
# so entry0 lands pdt+268 = gs+0x10c+16 = gs+0x11c
print("\n== entries ==")
ENT = 0x11c
for i in range(2):
    o = ENT + 540*i
    print("entry[%d] @gs+0x%x" % (i, o))
    print("   IsBad(+0)=", s32(g,o+0), " phyaddr(+4)=", hex(u32(g,o+4)),
          " headeraddr(+8)=", hex(u32(g,o+8)), " IsCurrent(+12)=", u32(g,o+12),
          " BootStart(+16)=", hex(u32(g,o+16)))
    print("   kernelStart(+20)=", hex(u32(g,o+20)), " fsStart(+24)=", hex(u32(g,o+24)))
    print("   +28..+44:", [hex(u32(g,o+x)) for x in range(28,48,4)])
    print("   +316 signsign:", g[o+316:o+316+32].hex(' '))
    print("   +508..+532:", [hex(u32(g,o+x)) for x in (508,512,516,520,524,528,532)])
    print("   SerialNum:", g[o+528:o+560].split(b'\0')[0])
    # string version fields maybe at +72
    print("   +72..+120:", g[o+72:o+120].split(b'\0')[0][:40])

print("\n== pdt_verinfo head ==")
print("bytes +0..+64:", p[0:64].hex(' '))
print("+256..+272:", [hex(u32(p,o)) for o in (256,260,264,268)])

print("\n== bootPara == gs ?", b == g)
