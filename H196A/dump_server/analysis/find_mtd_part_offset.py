#!/usr/bin/env python3
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

CANDS = {0x100000, 0x200000, 0x300000, 0x400000, 0x500000,
         0x700000, 0x800000, 0xA20000, 0x2000000, 0x3200000}
t = login('192.168.33.1', 'admin', '<password>')
for label, phys in [('mtd4', 0x46905000), ('mtd0', 0x469BB000)]:
    r = run(t, 'hexdump -s %d -n 1024 -v -e \'16/4 "%%08x " "\\n"\' /dev/mem' % phys)
    s = r.decode('latin1', 'replace').replace('\r', '')
    words = []
    for line in s.splitlines():
        line = line.strip()
        if re.fullmatch(r'[0-9a-f]{8}( [0-9a-f]{8})*', line):
            words.extend(int(x, 16) for x in line.split())
    print('=== %s: %d words ===' % (label, len(words)))
    for i, w in enumerate(words):
        if w in CANDS:
            print('  word[%3d] off=%#05x = %#010x' % (i, i * 4, w))
    # print tail region around sizeof(mtd_info)
    for i in range(0x30, 0x50, 4):
        print('  +0x%03x..: %s' % (i * 4, ' '.join('%08x' % w for w in words[i:i+4])))
t.close()
