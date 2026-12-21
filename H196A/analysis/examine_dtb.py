r"""Xem context DTB va phan vung 'other' trong bootloader."""
import os

MAIN = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_main128.bin"
d=open(MAIN,"rb").read()

for off in [0x56868,0x568f4,0x56909,0x56a53,0x56a90,0x56a98,0x56aa7,
            0x57c5b,0x57d47,0x40104,0x4060c,0x700a00,0x9f7ba0]:
    s=max(0,off-100); e=min(len(d),off+250)
    print("="*80)
    print("context @ 0x%x" % off)
    chunk=d[s:e]
    print("".join(chr(c) if 32<=c<127 else '.' for c in chunk))
    print("HEX:",chunk.hex(' ')[:400])

print("\n=== hash check ===")
old=open(r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin","rb").read(0x100000)
ub =open(r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin","rb").read()
import hashlib
print("old hash bytes",old[0x202d4:0x202f4].hex())
print("new hash bytes",ub[0x202d4:0x202f4].hex())
img2=bytearray(old); img2[0x202d4:0x202f4]=b"\0"*32
print("sha256 old zeroed",hashlib.sha256(bytes(img2)).hexdigest())
img3=bytearray(ub); img3[0x202d4:0x202f4]=b"\0"*32
print("sha256 ub zeroed",hashlib.sha256(bytes(img3)).hexdigest())
