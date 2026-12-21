import struct
p=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux.bin"
d=open(p,"rb").read()
off=0x5af560
for i in range(off, off+0x40*16, 16):
    chunk=d[i:i+16]
    txt=''.join(chr(c) if 32<=c<127 else '.' for c in chunk)
    print(f"{i:08x}  {chunk.hex(' ')}  {txt}")
print("---- search variants")
for name,pat in [("0xC05B7614",bytes.fromhex("14765bc0")),
                 ("0xC05AF614",bytes.fromhex("14f65ac0")),
                 ("0x005B7614",bytes.fromhex("14765b00"))]:
    print(name, d.find(pat))
lo=0x5af000; hi=0x5afa00
hits={}
for i in range(0,len(d)-4,4):
    w=struct.unpack_from("<I",d,i)[0]
    if 0xC0000000<=w<=0xC1000000:
        o=w-0xC0000000
        if lo<=o<hi:
            hits.setdefault(w,[]).append(i)
print("word-scan hits:", {hex(k):[hex(x) for x in v] for k,v in hits.items()})
