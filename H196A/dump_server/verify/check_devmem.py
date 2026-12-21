#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'ls -l /dev/mem /dev/kmem 2>&1',
    'hexdump -C -n 32 /dev/mem 2>&1',
    'hexdump -C -s 0x4060e600 -n 32 /dev/mem 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
