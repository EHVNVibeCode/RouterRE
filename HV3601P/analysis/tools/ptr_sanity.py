import struct
p=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux.bin"
d=open(p,"rb").read()
BASE=0xC0008000

def findall(pat):
    r=[];s=0
    while True:
        i=d.find(pat,s)
        if i<0:break
        r.append(i);s=i+1
    return r

tests=[b"Kernel panic - not syncing", b"Linux version", b"initcall", b"rcu_sched", b"versionstates", b"zte/verinfo", b"csp_versionstates_read", b"curverIsBad"]
for t in tests:
    offs=findall(t)
    print(t, [hex(x) for x in offs])
    for o in offs[:2]:
        va=BASE+o
        # search both bases
        for b in (BASE, 0xC0000000, 0xC0000000+0x8000, 0xC0100000):
            pat=struct.pack("<I", (b+o)&0xffffffff)
            locs=findall(pat)
            print(f"   off {o:#x} va(base {b:#x})={b+o:#x} ptr occurrences {[hex(x) for x in locs[:6]]} n={len(locs)}")
