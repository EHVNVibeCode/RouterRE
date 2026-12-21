#!/usr/bin/env python3
import struct
from capstone import *
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

print("=== pointer table @0x45EB40..0x45EBC0 ===")
for off in range(0x45EB40, 0x45EBC0, 16):
    ch = k[off:off + 16]
    vals = struct.unpack("<4I", ch)
    print("%06x %s  %s" % (off, " ".join("%08x" % v for v in vals), ch.hex(" ")))

for addr, lbl in [(LOAD + 0x45EB60, "table_entry"), (LOAD + 0x45EB64, "table_entry+4")]:
    pat = struct.pack("<I", addr)
    hits = []
    i = 0
    while True:
        i = k.find(pat, i)
        if i < 0: break
        hits.append(i); i += 1
    print(lbl, hex(addr), "refs", [hex(x) for x in hits])
    for h in hits[:5]:
        s = max(0, h - 0x40); e = h + 0x40
        print("--- context ---")
        for ins in md.disasm(k[s:e], LOAD + s):
            print("  %08x %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
