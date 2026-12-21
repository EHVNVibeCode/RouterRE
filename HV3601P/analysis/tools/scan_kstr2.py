import struct
p=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux.bin"
d=open(p,"rb").read()
def show(off,n=64):
    print(f"--- {off:#x} ---")
    for i in range(off,off+n,16):
        c=d[i:i+16]
        print(f"{i:08x}  {c.hex(' ')}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
show(0x5a71a0,0xc0)
show(0x5a7000,0x40)
# search 3-byte 14 76 5b
for pat in ["14765b","14765bc0","14f65ac0","1476bbc0","14f65b"]:
    b=bytes.fromhex(pat)
    idx=[];s=0
    while True:
        i=d.find(b,s)
        if i<0:break
        idx.append(hex(i));s=i+1
    print(pat, idx[:40], "count",len(idx))
# find all occurrences of absolute-looking pointers whose low24==0x5af614 or 0x5b7614
for lo24 in (0x5af614,0x5b7614):
    print("words low24",hex(lo24))
    for i in range(0,len(d)-4,4):
        w=struct.unpack_from("<I",d,i)[0]
        if (w & 0xFFFFFF)==lo24:
            print("  ",hex(i),hex(w))
