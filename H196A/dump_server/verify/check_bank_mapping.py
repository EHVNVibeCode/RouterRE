#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'hexdump -C -n 16 /dev/mtd8',
    'hexdump -C -s 0x2320000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xA20000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xA468F4 -n 32 /dev/mtd0',
    'hexdump -C -s 0x32468F4 -n 32 /dev/mtd0',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:1200])
t.close()
