#!/usr/bin/env python3
"""Locate the partition array actually used at stock boot by size/offset patterns."""
import struct

d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000


def find8(pat, label):
    offs = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        offs.append(i)
        i += 1
    print('%-45s %s' % (label, [hex(x) for x in offs]))
    return offs


print('== size/offset pair hits ==')
for sz, off, label in [
    (0x320000, 0x700000, 'kernel1 stock A'),
    (0x320000, 0x2000000, 'kernel2 stock'),
    (0xF40000, 0xA20000, 'rootfs A'),
    (0xF40000, 0x2320000, 'rootfs B'),
    (0x1900000, 0x700000, 'kernel1 template'),
    (0x1900000, 0x2000000, 'kernel2 template'),
]:
    find8(struct.pack('<QQ', sz, off), label)

print('\n== stock values at patched pointers ==')
for a in [0x200C4C, 0x45EB60, 0x45EB64, 0x436750, 0x4368B0]:
    print('%#x: %s  as word %#x' % (a, d[a:a+8].hex(' '), struct.unpack_from('<I', d, a)[0]))

print('\n== all words equal to array start/end ==')
for target in [LOAD + 0x436750, LOAD + 0x4368B0, LOAD + 0x436870]:
    pat = struct.pack('<I', target)
    offs = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        offs.append(i); i += 1
    print('word %#x at %s' % (target, [hex(x) for x in offs]))
