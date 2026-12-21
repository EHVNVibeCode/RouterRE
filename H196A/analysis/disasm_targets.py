r"""So sanh ham cu va ham moi ma U-Boot unlock tro toi."""
from capstone import *

OLD = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"
UB  = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin"
BASE = 0x47F00000
old=open(OLD,"rb").read(0x100000)
ub =open(UB,"rb").read()

md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=False

TARGETS = [
    ("OLD 0x1D754", 0x1D754, 0x60),
    ("NEW 0x2140",  0x2140,  0x20),
    ("OLD 0x1D75C", 0x1D75C, 0x60),
    ("NEW 0x2154",  0x2154,  0x14),
    ("OLD 0x1D750", 0x1D750, 0x60),
    ("NEW 0x216C",  0x216C,  0x90),
]

for name,off,n in TARGETS:
    print("="*70)
    print(name, "VA=%08x fileoff=%x" % (BASE+off,off))
    code=ub[off:off+n]
    for ins in md.disasm(code, BASE+off):
        print("  %08x: %-20s %s %s" % (ins.address, ins.bytes.hex(' '), ins.mnemonic, ins.op_str))
