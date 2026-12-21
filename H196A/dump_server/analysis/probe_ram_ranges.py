#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for off in [0x40000000, 0x40008000, 0x40100000, 0x40400000,
            0x405ba000, 0x4060e600, 0x40800000, 0x41000000, 0x44000000, 0x47f00000]:
    r = run(t, 'hexdump -C -s %d -n 16 /dev/mem 2>&1' % off)
    s = r.decode('latin1', 'replace').replace('\r', '').split('\n')
    print('%#x -> %s' % (off, ' | '.join(x.strip() for x in s[:3])))
t.close()
