#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /etc/inittab',
    'grep -n boot /etc/inittab 2>&1',
    'cat /defcfg/boot.log 2>&1; echo RC=$?',
    'ls -l /defcfg/boot.sh 2>&1',
    'cat /defcfg/boot.sh 2>&1',
    'cat /proc/mtd',
    'hexdump -C -s 0xF268F4 -n 32 /dev/mtd8',
    'hexdump -C -s 0xF26990 -n 32 /dev/mtd8',
    'mount | grep -E "usercfg|defcfg|root"',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2200])
t.close()
