#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /sys/class/mtd/mtd9/offset',
    'cat /sys/class/mtd/mtd9/size',
    'cat /sys/class/mtd/mtd9/name',
    'hexdump -C -s 0 -n 32 /dev/mtd9',
    'hexdump -C -s 0x04D7FFE0 -n 32 /dev/mtd9',
    'hexdump -C -s 0x3280000 -n 16 /dev/mtd0',
    'cat /proc/mtd',
]:
    print('===', c, '===')
    print(run(t, c, marker='__S9__').decode('latin1', 'replace').replace('\r', '')[:1200])
t.close()
