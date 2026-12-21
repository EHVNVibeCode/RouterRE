#!/usr/bin/env python3
"""Find all mtd_partition arrays in the stock decompressed kernel."""
import struct

P = r'Z:\VMShare\Router\H196A\dump_server\kernel_decompressed.bin'
d = open(P, 'rb').read()
LOAD = 0xC0008000
print('decompressed size %#x' % len(d))

NAMES = [b'Whole flash', b'Bootloader', b'tag', b'wifi', b'usercfg', b'defcfg',
         b'kernel1', b'kernel2', b'rootfs']
addrs = {}
for n in NAMES:
    hits = []
    i = 0
    while True:
        i = d.find(n + b'\x00', i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    addrs[n] = hits
    print('%-12s @ %s' % (n.decode(), [hex(x) for x in hits]))

# an array entry: name ptr at +0, size u64 at +8, offset u64 at +16
for name in [b'Whole flash', b'kernel1', b'rootfs']:
    ptr = LOAD + addrs[name][0]
    pat = struct.pack('<I', ptr)
    offs = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        offs.append(i)
        i += 1
    print('pointer to %-12s (%#x) at %s' % (name.decode(), ptr, [hex(x) for x in offs]))

for a in [0x3FE770, 0x436750]:
    print('\n=== stock bytes @%#x ===' % a)
    for j in range(10):
        o = a + j * 32
        nptr, pad, sz, off, flags, ofnode = struct.unpack_from('<IIQQII', d, o)
        nm = ''
        if LOAD <= nptr < LOAD + len(d):
            s = d[nptr - LOAD:nptr - LOAD + 24]
            nm = s.split(b'\x00')[0].decode('latin1', 'replace')
        print('  [%d] @%#x name=%#x %-14r size=%#x off=%#x flags=%#x ofnode=%#x'
              % (j, o, nptr, nm, sz, off, flags, ofnode))
