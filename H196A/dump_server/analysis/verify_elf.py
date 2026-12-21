#!/usr/bin/env python3
"""Kiem tra disassemble code cua ELF dump."""
import struct
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

for p in sys.argv[1:]:
    d = open(p, 'rb').read()
    print('=' * 78)
    print(p, 'len', len(d))
    e_entry = struct.unpack_from('<I', d, 24)[0]
    print('entry', hex(e_entry))
    off = e_entry - 0x10000  # file offset of code start (BASE=0x10000)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.detail = False
    n = 0
    for ins in md.disasm(d[off:off + 600], e_entry):
        print('  %08x: %-20s %s %s' % (ins.address, ins.bytes.hex(' '), ins.mnemonic, ins.op_str))
        n += 1
        if n > 120:
            break
