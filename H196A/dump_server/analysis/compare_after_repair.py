#!/usr/bin/env python3
"""Offline diff: old router flash after repair vs clean backup + spare stock."""
import hashlib
import struct

BASE = r"Z:\VMShare\Router\H196A\\"
DS = BASE + "dump_server\\"
cur = open(BASE + "H196A_old_after_repair.bin", "rb").read()
bak = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
spare = open(r"Z:\VMShare\Router\H196A\backups/router2/H196A_55_mtd0_main.bin", "rb").read()
v1 = open(DS + "kernel_with_storage.bin", "rb").read()
v2 = open(DS + "kernel_with_storage_v2.bin", "rb").read()

print('sizes cur=%#x bak=%#x' % (len(cur), len(bak)))

def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]

print('sha cur', sha(cur), 'bak', sha(bak), 'spare', sha(spare))

diff = [i for i in range(len(cur)) if cur[i] != bak[i]]
print('diff bytes vs clean backup:', len(diff))

# cluster per 128 KB erase block
blocks = sorted(set(i // 0x20000 for i in diff))
clusters = []
if blocks:
    s = p = blocks[0]
    for b in blocks[1:]:
        if b > p + 1:
            clusters.append((s, p))
            s = b
        p = b
    clusters.append((s, p))
print('changed erase blocks:', len(blocks), 'clusters:', len(clusters))
for a, b in clusters[:60]:
    lo, hi = a * 0x20000, (b + 1) * 0x20000 - 1
    nd = sum(1 for i in diff if lo <= i <= hi)
    print('  %#08x..%#08x  blocks=%d diffbytes=%d' % (lo, hi, b - a + 1, nd))
if len(clusters) > 60:
    print('  ... %d more clusters' % (len(clusters) - 60))

print('\n== key regions: cur vs stock backup ==')
regions = [
    ('U-Boot 0x00000..0x40000', 0, 0x40000),
    ('env 0xC0000..0xC4000', 0xC0000, 0xC4000),
    ('tag 0x100000..0x200000', 0x100000, 0x200000),
    ('wifi 0x200000..0x300000', 0x200000, 0x300000),
    ('usercfg 0x300000..0x500000', 0x300000, 0x500000),
    ('defcfg 0x500000..0x700000', 0x500000, 0x700000),
    ('bank A kernel 0x700000..0xA20000', 0x700000, 0xA20000),
    ('bank A rootfs 0xA20000..0x1960000', 0xA20000, 0x1960000),
    ('bank A verhdr 0x1960000..0x1980000', 0x1960000, 0x1980000),
    ('bank B kernel 0x2000000..0x2320000', 0x2000000, 0x2320000),
    ('bank B rootfs 0x2320000..0x3260000', 0x2320000, 0x3260000),
    ('bank B verhdr 0x3260000..0x3280000', 0x3260000, 0x3280000),
    ('free 0x3280000..0x8000000', 0x3280000, 0x8000000),
]
for name, a, b in regions:
    n = sum(1 for i in range(a, b) if cur[i] != bak[i])
    print('  %-42s diff=%d %s' % (name, n, 'SAME' if n == 0 else ''))

print('\n== bank A kernel identity ==')
ka = cur[0x700000:0xA20000]
for label, data in [('clean backup', bak[0x700000:0xA20000]),
                    ('spare stock', spare[0x700000:0xA20000]),
                    ('v1 patched', v1[0x700000:0xA20000]),
                    ('v2 patched', v2[0x700000:0xA20000])]:
    n = sum(1 for i in range(len(ka)) if ka[i] != data[i])
    print('  vs %-14s diff=%d' % (label, n))

print('\n== bank B kernel identity ==')
kb = cur[0x2000000:0x2320000]
for label, data in [('clean backup', bak[0x2000000:0x2320000]),
                    ('spare stock', spare[0x2000000:0x2320000])]:
    n = sum(1 for i in range(len(kb)) if kb[i] != data[i])
    print('  vs %-14s diff=%d' % (label, n))

print('\n== U-Boot env versioninfo ==')
for label, data in [('cur', cur), ('bak', bak), ('spare', spare)]:
    e = data[0xC0000:0xC2000]
    i = e.find(b'versioninfo=')
    print('  %-6s %r' % (label, e[i:i+70].split(b'\x00')[0] if i >= 0 else None))

print('\n== header fields ==')
for off, label in [(0x196003C, 'A ver CRC'), (0x326003C, 'B ver CRC'),
                   (0x700020, 'A uImage'), (0x2000020, 'B uImage')]:
    print('  %-12s cur=%s bak=%s v2=%s' % (
        label, cur[off:off+16].hex(' '), bak[off:off+16].hex(' '), v2[off:off+16].hex(' ')))
