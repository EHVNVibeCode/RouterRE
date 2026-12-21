#!/usr/bin/env python3
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TARGET = 0xC0208C44
found = []
for off in range(0, len(d) - 4, 4):
    word = struct.unpack_from('<I', d, off)[0]
    if (word & 0x0F000000) != 0x0B000000:  # BL
        continue
    for ins in md.disasm(struct.pack('<I', word), LOAD + off):
        if ins.mnemonic == 'bl' and ins.op_str.lstrip('#').lower() == hex(TARGET).lower():
            found.append(ins.address)
        break
print('callers of %#x: %s' % (TARGET, [hex(x) for x in found]))

def dis(start, end, label):
    print('\n=== %s ===' % label)
    for ins in md.disasm(d[start:end], LOAD + start):
        print('%08x  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))

for addr in found:
    off = addr - LOAD
    dis(off - 64, off + 128, 'caller @%#x' % addr)
