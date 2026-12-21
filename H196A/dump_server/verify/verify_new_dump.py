#!/usr/bin/env python3
import os
import struct
import zlib

BASE = r'Z:\VMShare\Router\H196A\\'
new = open(r'Z:\VMShare\Router\H196A\backups/router2/H196A_55_mtd0_main.bin', 'rb').read()
old = open(BASE + 'backups/router1/H196A_live_mtd0_main_1.bin', 'rb').read()
print('size new=%d (0x%X) old=%d (0x%X) equal_size=%s'
      % (len(new), len(new), len(old), len(old), len(new) == len(old)))

for off in [0x700020, 0x2000020]:
    h = new[off:off + 0x40]
    print('uImage @%#x magic=%s dsz=%#x load=%#08x dcrc=%08x name=%s'
          % (off, h[:4].hex(), struct.unpack_from('>I', h, 12)[0],
             struct.unpack_from('>I', h, 16)[0], struct.unpack_from('>I', h, 0x18)[0],
             h[0x20:0x32].decode('latin1', 'replace')))
for off in [0x700a00, 0xa00360, 0x2300a00, 0x2300360]:
    print('DT magic @%#x = %s' % (off, new[off:off + 4].hex(' ')))

for off in [0x196003C, 0x1960048]:
    print('ver hdr @%#x new=%08x old=%08x' % (off, struct.unpack_from('<I', new, off)[0],
                                              struct.unpack_from('<I', old, off)[0]))

# diff map against old backup
diff = [i for i in range(len(new)) if new[i] != old[i]]
print('diff bytes vs old backup:', len(diff))
clusters = []
if diff:
    s = p = diff[0]
    for x in diff[1:]:
        if x - p > 0x10000:
            clusters.append((s, p)); s = x
        p = x
    clusters.append((s, p))
for a, b in clusters[:20]:
    print('  %#x..%#x len=%#x' % (a, b, b - a + 1))

# CRC sanity on kernel A
C = 0x700020
dcrc = struct.unpack_from('>I', new, C + 0x18)[0]
actual = zlib.crc32(new[C + 0x40:C + 0x40 + struct.unpack_from('>I', new, C + 12)[0]]) & 0xFFFFFFFF
print('kernel A uImage dcrc stored=%08x actual=%08x match=%s' % (dcrc, actual, dcrc == actual))
