#!/usr/bin/env python3
"""Disassemble the code paths that use the mtd_partition array."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False

def dis(start, end, label):
    print('\n=== %s: file %#x..%#x (virt %#x..%#x) ===' %
          (label, start, end, LOAD + start, LOAD + end))
    for ins in md.disasm(d[start:end], LOAD + start):
        note = ''
        # literal loads (pc-relative) -> show target word
        if ins.mnemonic in ('ldr', 'add', 'sub') and ins.op_str.endswith(']'):
            pass
        print('%08x  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))

dis(0x200C20, 0x200C70, 'get partitions fn')
dis(0x200E90, 0x200F30, 'code near 0x200EE4 literal')
dis(0x45EA80, 0x45EB50, 'code before 0x45EB pool')
print('\n=== literal pool @file 0x45EB50 ===')
for o in range(0x45EB50, 0x45EB80, 4):
    print('%08x: %08x' % (LOAD + o, struct.unpack_from('<I', d, o)[0]))
