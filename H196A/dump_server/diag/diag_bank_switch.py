#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/cmdline',
    'cat /proc/mtd',
    'hexdump -C -s 0x140000 -n 16 /dev/mtd0 2>&1',
    'hexdump -C -s 0x145000 -n 16 /dev/mtd0 2>&1',
    'cat /proc/zte/verinfo/loadtype 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:1500])
t.close()
