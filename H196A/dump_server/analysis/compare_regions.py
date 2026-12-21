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


REGIONS = [
    ('tag 0x100000', 0x100000, 256),
    ('verA 0x1960000', 0x1960000, 256),
    ('verB 0x3260000', 0x3260000, 256),
    ('rootfsA block121 0x1940000', 0x1940000, 256),
    ('rootfsB block121 0x3240000', 0x3240000, 256),
    ('uboot 0x202d4', 0x202D4, 64),
    ('uboot 0x5ded4', 0x5DED4, 32),
]
t = login('192.168.33.1', 'admin', '<password>')
for name, off, n in REGIONS:
    r = run(t, 'hexdump -C -s %d -n %d /dev/mtd0' % (off, n))
    got = parse(r)
    exp = orig[off:off+n]
    same = got == exp
    diffs = [i for i in range(min(len(got), len(exp))) if got[i] != exp[i]]
    print('%s len=%d same=%s diffs=%d first=%s' % (name, len(got), same, len(diffs), [hex(off+d) for d in diffs[:12]]))
    if not same and got:
        print('  got', got[:64].hex(' '))
        print('  exp', exp[:64].hex(' '))
t.close()
