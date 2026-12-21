#!/usr/bin/env python3
import struct
from capstone import *
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
# getter at virtual 0xC0208C44 -> file 0x200C44 ; find BL to it
target = 0xC0208C44
# BL encoding: cond 1011 imm24 ; compute
for off in range(0, len(k) - 4, 4):
    w = struct.unpack_from("<I", k, off)[0]
    if (w & 0x0F000000) == 0x0B000000:  # BL
        imm = w & 0x00FFFFFF
        if imm & 0x800000: imm -= 0x1000000
        dest = LOAD + off + 8 + imm * 4
        if dest == target:
            print("BL to getter at file %#x (virt %#x)" % (off, LOAD + off))
            s = max(0, off - 0x60); e = off + 0x80
            for i in md.disasm(k[s:e], LOAD + s):
                print("  %08x  %-8s %s" % (i.address, i.mnemonic, i.op_str))
