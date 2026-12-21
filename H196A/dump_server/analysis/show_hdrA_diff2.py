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
        p = line.strip().split()
        if len(p) >= 2 and re.fullmatch(r'[0-9a-f]{8}', p[0]):
            hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-f]{2}', x))
    return bytes.fromhex(hx)


t = login('192.168.33.1', 'admin', '<password>')
for label, off in [('A', 0x1960000), ('B', 0x3260000)]:
    got = parse(run(t, 'hexdump -C -s %d -n 1024 /dev/mtd0' % off))
    exp = orig[off:off + 1024]
    print('===', label, '===')
    for i in range(0, 0x200, 16):
        if got[i:i+16] != exp[i:i+16]:
            print('%04x NOW %s' % (i, got[i:i+16].hex(' ')))
            print('     ORG %s' % exp[i:i+16].hex(' '))
t.close()
