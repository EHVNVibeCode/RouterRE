#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/zte/verinfo/versionstates',
    'cat /proc/zte/verinfo/softVersion',
    'hexdump -C -s 0x1940000 -n 32 /dev/mtd0',
    'hexdump -C -s 0x1942680 -n 48 /dev/mtd0',
    'hexdump -C -s 0x700020 -n 16 /dev/mtd0',
    'hexdump -C -s 0x2000020 -n 16 /dev/mtd0',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2500])
t.close()
