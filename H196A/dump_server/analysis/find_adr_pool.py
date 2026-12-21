#!/usr/bin/env python3
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
lo, hi = LOAD + 0x45EB50, LOAD + 0x45EB90
for off in range(0, len(d) - 4, 4):
    word = struct.unpack_from('<I', d, off)[0]
    for ins in md.disasm(struct.pack('<I', word), LOAD + off):
        if ins.mnemonic.startswith('adr') and '#' in ins.op_str:
            try:
                t = int(ins.op_str.split('#')[1].strip(), 0)
            except Exception:
                break
            if lo <= t < hi:
                print('code %#x: %s %s -> %#x' % (ins.address, ins.mnemonic, ins.op_str, t))
        break
