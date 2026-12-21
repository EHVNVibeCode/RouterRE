#!/usr/bin/env python3
"""Find PC-relative literal loads that reference the 0x45EBxx pool."""
import re
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
pool_lo, pool_hi = LOAD + 0x45EB50, LOAD + 0x45EB90
hits = []
for off in range(0, len(d) - 4, 4):
    word = struct.unpack_from('<I', d, off)[0]
    # quick filter: only plausible ldr pc instructions (cond 1110, 0x51......)
    if (word & 0x0F000000) != 0x05000000 or (word & 0x0000F000) != 0x0000F000:
        continue
    for ins in md.disasm(struct.pack('<I', word), LOAD + off):
        if ins.mnemonic != 'ldr' or '[pc' not in ins.op_str:
            break
        m = re.search(r'#(0x[0-9a-f]+|\d+)', ins.op_str)
        if not m:
            break
        imm = int(m.group(1), 0)
        sign = -1 if '-' in ins.op_str.split('#')[0][-2:] else 1
        target = (ins.address + 8 + sign * imm) & ~3
        if pool_lo <= target < pool_hi:
            hits.append((ins.address, target, ins.op_str))
        break

print('pool range %#x..%#x' % (pool_lo, pool_hi))
for addr, target, op in hits:
    print('code %#x loads %#x via %s' % (addr, target, op))
