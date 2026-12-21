#!/usr/bin/env python3
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TARGETS = {0xC01E6120: 'add_mtd_partitions', 0xC0208C44: 'get_ft_nand_partitions'}
found = {v: [] for v in TARGETS.values()}
for off in range(0, len(d) - 4, 4):
    word = struct.unpack_from('<I', d, off)[0]
    if (word & 0x0F000000) != 0x0B000000:
        continue
    for ins in md.disasm(struct.pack('<I', word), LOAD + off):
        if ins.mnemonic == 'bl':
            try:
                t = int(ins.op_str.lstrip('#'), 0)
            except Exception:
                break
            if t in TARGETS:
                found[TARGETS[t]].append(ins.address)
        break
for k, v in found.items():
    print('%s callers: %s' % (k, [hex(x) for x in v]))

def dis(addr, label, before=96, after=64):
    off = addr - LOAD
    print('\n=== %s @%#x ===' % (label, addr))
    for i in md.disasm(d[off - before:off + after], addr - before):
        print('%08x  %-8s %s' % (i.address, i.mnemonic, i.op_str))

for a in found['add_mtd_partitions']:
    dis(a, 'add_mtd_partitions caller')
