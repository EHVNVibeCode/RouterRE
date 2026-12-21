#!/usr/bin/env python3
"""Build write/read ELFs targeting bank B absolute offsets on /dev/mtd0."""
import os
import sys

HERE = r'Z:\VMShare\Router\H196A\dump_server'
BASE = r'Z:\VMShare\Router\H196A'
sys.path.insert(0, HERE)
from make_mtd_write_elf import build as build_wr
from make_dump_elf import build as build_rd

# bank B env is a known-good block from the post-repair backup
repair = open(os.path.join(BASE, 'H196A_old_after_repair.bin'), 'rb').read()
envB = repair[0xC0000:0xC1000]
assert envB.find(b'versioninfo=') >= 0
print('envB versioninfo:', envB[envB.find(b'versioninfo='):].split(b'\x00')[0].decode())
open(os.path.join(HERE, 'env_bankB.bin'), 'wb').write(envB)

# writers: dev=/dev/mtd0, src=/tmp/<name>, absolute offset
for out, src, off in [
    ('wr_kernB.elf', '/tmp/kernB.bin', 0x2000000),
    ('wr_hookB.elf', '/tmp/hookB.bin', 0x3240000),
    ('wr_envB.elf', '/tmp/envB.bin', 0xC0000),
]:
    open(os.path.join(HERE, out), 'wb').write(build_wr('/dev/mtd0', src, off))
    print('built', out, 'offset', hex(off))

# readers
for out, port, start, length in [
    ('rd_kernB.elf', 9700, 0x2000000, 0x320000),
    ('rd_hookB.elf', 9701, 0x3240000, 0x20000),
    ('rd_envB.elf', 9702, 0xC0000, 0x1000),
]:
    open(os.path.join(HERE, out), 'wb').write(
        build_rd('192.168.33.2', port, 'main', dev_path='/dev/mtd0',
                 start=start, length=length))
    print('built', out, 'port', port, 'len', hex(length))
