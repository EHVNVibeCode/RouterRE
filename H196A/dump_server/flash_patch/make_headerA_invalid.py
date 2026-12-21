#!/usr/bin/env python3
"""Prepare bank-A 128KB header block with invalid header CRC, plus restore block."""
import os
import sys

HERE = r'Z:\VMShare\Router\H196A\dump_server'
BASE = r'Z:\VMShare\Router\H196A'
sys.path.insert(0, HERE)
from make_mtd_write_elf import build as build_wr
from make_dump_elf import build as build_rd

cur = open(os.path.join(BASE, 'H196A_bankB_patched.bin'), 'rb').read()
blk = bytearray(cur[0x1960000:0x1980000])
assert len(blk) == 0x20000
print('orig header CRC @+0x1FC:', blk[0x1FC:0x200].hex(' '))
print('orig kernel CRC @+0x3C :', blk[0x3C:0x40].hex(' '))

# invalidate only the header CRC; kernel/rootfs CRCs and all payload stay intact
restore = bytes(blk)
invalid = bytearray(blk)
invalid[0x1FC:0x200] = b'\x00\x00\x00\x00'
open(os.path.join(HERE, 'hdrA_invalid.bin'), 'wb').write(bytes(invalid))
open(os.path.join(HERE, 'hdrA_restore.bin'), 'wb').write(restore)
print('wrote hdrA_invalid.bin / hdrA_restore.bin')

for out, src in [('wr_hdrA_invalid.elf', '/tmp/hdr.bin'),
                 ('wr_hdrA_restore.elf', '/tmp/hdr.bin')]:
    open(os.path.join(HERE, out), 'wb').write(build_wr('/dev/mtd0', src, 0x1960000))
    print('built', out)

open(os.path.join(HERE, 'rd_hdrA.elf'), 'wb').write(
    build_rd('192.168.33.2', 9703, 'main', dev_path='/dev/mtd0',
             start=0x1960000, length=0x20000))
print('built rd_hdrA.elf port 9703')
