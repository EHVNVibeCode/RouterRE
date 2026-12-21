#!/usr/bin/env python3
"""Prepare bank-B header block with kernel CRC zeroed (to force fallback to A),
plus the untouched restore block, and their ELF writers/readers."""
import os
import sys

HERE = r'Z:\VMShare\Router\H196A\dump_server'
BASE = r'Z:\VMShare\Router\H196A'
sys.path.insert(0, HERE)
from make_mtd_write_elf import build as build_wr
from make_dump_elf import build as build_rd

cur = open(os.path.join(BASE, 'H196A_both_banks_final.bin'), 'rb').read()
blk = bytearray(cur[0x3260000:0x3280000])
assert len(blk) == 0x20000
assert blk[0x3C:0x40] == bytes.fromhex('5363882f'), blk[0x3C:0x40].hex()
print('orig B kernel CRC:', blk[0x3C:0x40].hex(' '))
print('orig B header CRC:', blk[0x1FC:0x200].hex(' '))

restore = bytes(blk)
invalid = bytearray(blk)
invalid[0x3C:0x40] = b'\x00' * 4
open(os.path.join(HERE, 'hdrB_badkcrc.bin'), 'wb').write(bytes(invalid))
open(os.path.join(HERE, 'hdrB_restore.bin'), 'wb').write(restore)
print('wrote hdrB_badkcrc.bin / hdrB_restore.bin')

for out in ['wr_hdrB_badkcrc.elf', 'wr_hdrB_restore.elf']:
    open(os.path.join(HERE, out), 'wb').write(build_wr('/dev/mtd0', '/tmp/hdr.bin', 0x3260000))
    print('built', out)
open(os.path.join(HERE, 'rd_hdrB.elf'), 'wb').write(
    build_rd('192.168.33.2', 9704, 'main', dev_path='/dev/mtd0',
             start=0x3260000, length=0x20000))
print('built rd_hdrB.elf port 9704')
