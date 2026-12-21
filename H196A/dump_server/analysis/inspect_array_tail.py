#!/usr/bin/env python3
import struct
d = open(r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin', 'rb').read()
LOAD = 0xC0008000

print('== bytes 0x436820..0x436940 ==')
a, b = 0x436820, 0x436940
for o in range(a, b, 16):
    blk = d[o:o+16]
    print('%#x  %s  %s' % (o, blk.hex(' '),
          ''.join(chr(x) if 32 <= x < 127 else '.' for x in blk)))

print('\n== references to each entry address ==')
for i in range(12):
    addr = LOAD + 0x436750 + i*32
    pat = struct.pack('<I', addr)
    offs = []
    j = 0
    while True:
        j = d.find(pat, j)
        if j < 0: break
        offs.append(j); j += 1
    print('entry %d %#x -> %s' % (i, addr, [hex(x) for x in offs]))

print('\n== context around reference sites ==')
for site in [0x200C4C, 0x200EE4, 0x45EB60, 0x45EB64]:
    print('\n--- %#x ---' % site)
    for o in range(site-16, site+20, 4):
        print('%#x: %08x' % (o, struct.unpack_from('<I', d, o)[0]))
