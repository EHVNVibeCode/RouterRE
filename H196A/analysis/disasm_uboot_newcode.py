r"""Disassemble code moi duoc chen vao U-Boot unlocked (VA base 0x47F00000)."""
from capstone import *
from capstone.arm import *

UB  = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin"
OLD = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"
BASE = 0x47F00000
ub = open(UB,"rb").read()
old = open(OLD,"rb").read(0x100000)

START = 0x2100
END   = 0x2200
code = ub[START:END]
oldcode = old[START:END]

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False
print("=== UNLOCKED code 0x%08x..0x%08x ===" % (BASE+START, BASE+END))
for ins in md.disasm(code, BASE+START):
    o = ins.address - BASE
    tag = ""
    if oldcode[o:o+4] != ub[o:o+4]:
        tag = "  <<< CHANGED from " + oldcode[o:o+4].hex(' ')
    print("  0x%08x: %-20s %-8s %s%s" % (ins.address, ins.bytes.hex(' '), ins.mnemonic, ins.op_str, tag))

print("\n=== old code same region ===")
for ins in md.disasm(oldcode, BASE+START):
    o = ins.address - BASE
    if oldcode[o:o+4] != ub[o:o+4]:
        print("  0x%08x: %-20s %-8s %s" % (ins.address, ins.bytes.hex(' '), ins.mnemonic, ins.op_str))
