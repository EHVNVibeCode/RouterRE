#!/usr/bin/env python3
"""Read-only inspection before editing boot.sh."""
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
cmds = [
    'cat /defcfg/boot.sh',
    'cat /defcfg/boot.log',
    'ls -l /dev/mtd9 /dev/mtdblock9 2>&1',
    'ls -l /dev/mtdblock* 2>&1',
    'cat /proc/mounts',
    'cat /proc/filesystems',
    'ls -ld /defcfg /mnt /tmp /storage 2>&1',
    'df -h 2>&1',
]
for c in cmds:
    print('===', c, '===')
    print(run(t, c, marker='__BE__').decode('latin1', 'replace').replace('\r', '')[:2500])
t.close()
