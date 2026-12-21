#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phan tich bang partition tinh trong vmlinux + cac call site mtd."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

VML = r'Z:\VMShare\Router\router_live\vmlinux.bin'
BASE = 0xc0008000
d = open(VML, 'rb').read()


def u32(addr):
    return struct.unpack_from('<I', d, addr - BASE)[0]


def cstr(addr):
    off = addr - BASE
    end = d.index(b'\0', off)
    return d[off:end].decode('latin1')


def dump_part_table(addr, count=16, entsz=0x20):
    print('=== partition table @ %08x (entsz=%#x) ===' % (addr, entsz))
    for i in range(count):
        e = addr + i * entsz
        name = u32(e)
        size = struct.unpack_from('<Q', d, e - BASE + 8)[0]
        off = struct.unpack_from('<Q', d, e - BASE + 16)[0]
        flags = u32(e + 24)
        nm = cstr(name) if 0xc0008000 <= name < BASE + len(d) else '?'
        print('%2d %08x name=%-16s size=%#010x off=%#010x flags=%#x' %
              (i, e, nm, size, off, flags))
        if name == 0:
            break


def dis(a, b, label=''):
    print('=== %s %08x..%08x ===' % (label, a, b))
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for ins in md.disasm(d[a - BASE:b - BASE], a):
        print('%08x  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))


print('get_ft_nand_partitions literal @ c000c4e8 =', hex(u32(0xc000c4e8)))
dump_part_table(u32(0xc000c4e8))
dis(0xc024ac00, 0xc024ae9c, 'denali_init tail')
dis(0xc0223244, 0xc0223360, 'mtd_device_parse_register')
dis(0xc024d580, 0xc024d6a0, 'spifc parts site')
