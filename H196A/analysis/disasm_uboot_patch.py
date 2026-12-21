r"""Disassemble vung patch U-Boot bang capstone."""
from capstone import *
from capstone.arm import *

OLD = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"
UB  = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin"

old = open(OLD,"rb").read(0x100000)
ub = open(UB,"rb").read()

BASE = 0x5ded4 - 0x40   # vung can disasm
LENGTH = 0x100

for label,data in (("ORIGINAL",old),("UNLOCKED",ub)):
    print("="*70)
    print(label, "around 0x5ded4")
    code = data[BASE:BASE+LENGTH]
    for mode,name in ((CS_MODE_ARM,"ARM"),(CS_MODE_THUMB,"THUMB")):
        md=Cs(CS_ARCH_ARM, mode)
        md.detail=False
        print("--- %s ---" % name)
        for ins in md.disasm(code, BASE):
            mark = " <<< PATCH" if 0x5ded4 <= ins.address <= 0x5dedd else ""
            print("  0x%06x: %-20s %s%s" % (ins.address, ins.bytes.hex(' '), ins.mnemonic+' '+ins.op_str, mark))
        print()
