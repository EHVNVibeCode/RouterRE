#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'hexdump -C -s 0xF268F4 -n 96 /dev/mtd8',
    'hexdump -C -s 0xF20000 -n 32 /dev/mtd8',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
