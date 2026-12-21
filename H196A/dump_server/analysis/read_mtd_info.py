#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

MTDS = {
    0: 0xC69BB000, 1: 0xC69BB800, 2: 0xC6904000, 3: 0xC6904800,
    4: 0xC6905000, 5: 0xC6905800, 6: 0xC6906000, 7: 0xC6906800,
    8: 0xC6907000,
}
t = login('192.168.33.1', 'admin', '<password>')
for i, va in MTDS.items():
    phys = va - 0x80000000
    r = run(t, 'hexdump -s %d -n 256 -v -e \'16/4 "%%08x " "\\n"\' /dev/mem' % phys)
    s = r.decode('latin1', 'replace').replace('\r', '')
    print('=== mtd%d VA=%#x phys=%#x ===' % (i, va, phys))
    print(s[:1600])
t.close()
