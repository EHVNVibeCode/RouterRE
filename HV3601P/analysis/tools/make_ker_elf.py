import struct, os
SRC=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux.bin"
DST=r"Z:\VMShare\Router\analysis\out\kernel_vmlinux_arm.elf"
data=open(SRC,"rb").read()
BASE=0xC0008000
OFF=0x1000
e_ident=bytes([0x7f])+b"ELF"+bytes([1,1,1,0])+bytes(8)
ehdr=struct.pack("<16sHHIIIIIHHHHHH",
    e_ident, 2, 40, 1, BASE, 52, 0, 0x05000000,
    52, 32, 1, 40, 0, 0)
phdr=struct.pack("<IIIIIIII",
    1, OFF, BASE, BASE, len(data), len(data), 5, 0x1000)
out=bytearray()
out+=ehdr
out+=phdr
out+=b"\x00"*(OFF-len(out))
out+=data
open(DST,"wb").write(out)
print("wrote",DST,len(out),"payload",len(data))
