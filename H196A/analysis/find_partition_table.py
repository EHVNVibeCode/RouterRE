r"""Tim bang phan vung hardcode trong kernel qua cac hang so offset/size."""
import struct

d=open(r"H196A\backups/firmware/H196A_P1N6_main128.bin","rb").read()
# kernel1 region 0x700020 + 64 .. +3118278 ; kernel2 0x2000020...
KERNELS=[(0x700020+64,0x700020+64+3118278,"kernel1"),
         (0x2000020+64,0x2000020+64+3118278,"kernel2")]

# known from live router /proc/mtd (offset, size, erasesize)
KNOWN=[(0,0x100000),(0x100000,0x100000),(0x200000,0x100000),
       (0x300000,0x200000),(0x500000,0x200000),
       (0x700000,0x320000),(0xA20000,0xF40000),(0x2000000,0x320000)]

for a,b,name in KERNELS:
    img=d[a:b]
    print("="*70)
    print(name,"len",len(img))
    # find 4-byte LE sequences matching offsets
    for off,size in KNOWN:
        pat=struct.pack("<II",off,size)
        hits=[]; i=img.find(pat)
        while i!=-1 and len(hits)<10:
            hits.append(i); i=img.find(pat,i+1)
        if hits:
            print("  off=%08x size=%08x -> hits at %s" % (off,size," ".join(hex(h) for h in hits)))
    # also look for 0xF40000 alone + surrounding
    for val in (0xF40000,0x320000,0x200000,0x100000,0x8000000,0x6000000):
        pat=struct.pack("<I",val)
        hits=[]; i=img.find(pat)
        while i!=-1 and len(hits)<6:
            hits.append(i); i=img.find(pat,i+1)
        if hits:
            print("  val %08x hits %s" % (val," ".join(hex(h) for h in hits[:6])))
