#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Liet ke symbol import/export trong cac kernel module .ko cua rootfs."""
import glob
import os
import struct
import sys

ROOT = r'Z:\VMShare\Router\analysis\rootfs\kmodule'


def parse_elf(path):
    d = open(path, 'rb').read()
    if d[:4] != b'\x7fELF' or d[4] != 1 or d[5] != 1:
        return None
    e_shoff, = struct.unpack_from('<I', d, 0x20)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', d, 0x2e)
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        name, stype, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', d, o)
        secs.append(dict(name=name, type=stype, addr=addr, off=off, size=size, link=link, info=info, entsize=entsize))
    shstr = secs[e_shstrndx]
    def sname(s):
        o = shstr['off'] + s['name']
        return d[o:d.index(b'\0', o)].decode('latin1')
    for s in secs:
        s['sname'] = sname(s)
    symtab = next((s for s in secs if s['sname'] == '.symtab'), None)
    strtab = next((s for s in secs if s['sname'] == '.strtab'), None)
    if not symtab or not strtab:
        return None
    syms = []
    for o in range(symtab['off'], symtab['off'] + symtab['size'], 16):
        nm, val, sz, info, other, shndx = struct.unpack_from('<IIIBBH', d, o)
        so = strtab['off'] + nm
        name = d[so:d.index(b'\0', so)].decode('latin1')
        syms.append((name, val, sz, info, shndx))
    return syms, [s['sname'] for s in secs]


KEY = ['get_ft_nand_partitions', 'mtd_add_partition', 'add_mtd_partitions', 'mtd_device_parse_register',
       'mtd_device_register', 'mtd_device_unregister', 'del_mtd_partitions', 'parse_mtd_partitions',
       'pt_info', 'ptPartition_info', 'bootPara', 'isOpenFW', 'zte_token', 'mtdparts',
       'nand_scan_ident', 'nand_scan_tail', 'mtd_erase', 'mtd_read', 'mtd_write']

for fn in sorted(glob.glob(os.path.join(ROOT, '*.ko'))):
    r = parse_elf(fn)
    if not r:
        continue
    syms, secs = r
    undef = [(n, v) for (n, v, sz, info, shndx) in syms if shndx == 0]
    exp = [(n, v) for (n, v, sz, info, shndx) in syms if shndx != 0 and info >> 4 in (1, 2)]
    hits_u = [n for n, _ in undef if any(k in n for k in KEY)]
    hits_e = [n for n, _ in exp if any(k in n for k in KEY)]
    interesting = [n for n, _ in undef if n.startswith('mtd') or n.startswith('nand')]
    print('==', os.path.basename(fn), 'sections:', ','.join(secs))
    if hits_u:
        print('   UNDEF refs :', hits_u)
    if hits_e:
        print('   EXPORTED   :', hits_e)
    if interesting:
        print('   mtd/nand U :', interesting)
