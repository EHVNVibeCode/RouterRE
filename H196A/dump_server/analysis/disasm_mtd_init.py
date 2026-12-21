#!/usr/bin/env python3
from capstone import *
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for s, e, lbl in [(0x200BF0, 0x200D40, "func near array base ref"),
                  (0x200E90, 0x200F40, "func near array end ref")]:
    print("=== %s %#x..%#x ===" % (lbl, s, e))
    for i in md.disasm(k[s:e], LOAD + s):
        print("%08x  %-8s %s" % (i.address, i.mnemonic, i.op_str))
