import zlib, struct, os
OUT=r"Z:\VMShare\Router\analysis\out"
def crc(b): return zlib.crc32(b)&0xffffffff
def load(n): return open(os.path.join(OUT,n),"rb").read()
files=["bankA_meta_0x1AA0000.bin","bankB_meta_0x38A0000.bin","bankA_meta_now.bin","bankB_meta_now.bin","headerA_patched.bin","headerB_patched.bin","after_A_hdrA.bin"]
for n in files:
    p=os.path.join(OUT,n)
    if not os.path.exists(p): print(n,"missing"); continue
    h=load(n)
    stored=struct.unpack_from("<I",h,0x1fc)[0]
    cands={
      "crc[0:1fc]":crc(h[0:0x1fc]),
      "crc[0:200]":crc(h[0:0x200]),
      "crc[0:1fc]@1fc=0":crc(h[0:0x1fc]+b"\0\0\0\0"),
      "crc[0:1f8]":crc(h[0:0x1f8]),
      "crc[0x30:0x70]":crc(h[0x30:0x70]),
      "crc[0x40:0x50]":crc(h[0x40:0x50]),
    }
    print(n,"stored@1fc=%08x"%stored)
    for k,v in cands.items():
        print("   %-20s %08x %s"%(k,v,"MATCH" if v==stored else ""))
# also check original headers from full dump
full=open(r"Z:\VMShare\Router\dumps_programmer\new_dump.bin","rb").read()
for nm,off in [("origA",0x1AA0000),("origB",0x38A0000)]:
    h=full[off:off+0x200]
    stored=struct.unpack_from("<I",h,0x1fc)[0]
    print(nm,"stored@1fc=%08x"%stored,
          "crc[0:1fc]=%08x"%crc(h[0:0x1fc]),
          "crc[0:200]=%08x"%crc(h[0:0x200]),
          "crc[0:1fc]+0=%08x"%crc(h[0:0x1fc]+b"\0"*4))
