import struct, capstone
p=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux.bin"
d=open(p,"rb").read()
BASE=0xC0008000
md=capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
md.detail=False
targets={
 "gs_ztebootinfo":0xC0696DDC,
 "bootPara":0xC069613C,
 "gs_versioninfo":0xC0697330,
 "back_versioninfo":0xC0696748,
 "pdt_verinfo":0xC069685C,
 "ptVerInfo":0xC08364D4,
 "bootPara+268":0xC0696248,
 "gs_ztebootinfo_end?":0xC0697380,
}
for name,addr in targets.items():
    pat=struct.pack("<I",addr)
    hits=[];s=0
    while True:
        i=d.find(pat,s)
        if i<0:break
        hits.append(i);s=i+1
    print(f"\n### {name} {addr:#x} hits={len(hits)} {[hex(x) for x in hits]}")
    for h in hits:
        # disassemble 0x60 bytes before h (align to 4) and 0x20 after
        start=max(0,h-0x60)&~3
        print(f"  --- pool at file {h:#x} vaddr {BASE+h:#x} ---")
        code=d[start:h+4]
        va=BASE+start
        for ins in md.disasm(code, va):
            mark=" <== LDR-POOL" if ins.address<BASE+h<ins.address+4 else ""
            print(f"    {ins.address:#010x}: {ins.mnemonic:8s} {ins.op_str}{mark}")
