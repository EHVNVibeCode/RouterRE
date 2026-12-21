#!/usr/bin/env python3
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

orig = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()


def parse(r):
    s = r.decode('latin1', 'replace').replace('\r', '')
    hx = ''
    for line in s.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and re.fullmatch(r'[0-9a-f]{8}', parts[0]):
            hx += ''.join(p for p in parts[1:] if re.fullmatch(r'[0-9a-f]{2}', p))
    return bytes.fromhex(hx)


t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/zte/verinfo/versionstates',
    'ls -laR /proc/zte 2>&1',
    'cat /proc/zte/sys/* 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:4000])

for label, off in [('A', 0x1960000), ('B', 0x3260000)]:
    r = run(t, 'hexdump -C -s %d -n 256 /dev/mtd0' % off)
    got = parse(r)
    exp = orig[off:off + 256]
    diffs = [i for i in range(min(len(got), len(exp))) if got[i] != exp[i]]
    print('=== header', label, 'diffs', len(diffs), [hex(off + d) for d in diffs[:20]], '===')
    if diffs:
        for i in range(0x80, 0xD0, 16):
            print('%04x got %s' % (i, got[i:i + 16].hex(' ')))
            print('     exp %s' % exp[i:i + 16].hex(' '))
t.close()
