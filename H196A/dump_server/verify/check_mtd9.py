#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'hexdump -C -n 32 /dev/mtd9 2>&1',
    'ls -la /sys/class/mtd/mtd9 2>&1',
    'cat /sys/class/mtd/mtd9/name /sys/class/mtd/mtd9/size 2>&1',
    'grep -i mtd /proc/kallsyms 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:6000])
t.close()
