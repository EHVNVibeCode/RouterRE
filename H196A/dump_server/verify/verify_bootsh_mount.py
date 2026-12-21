#!/usr/bin/env python3
"""Run the installed boot.sh once and verify the storage mount result."""
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
cmds = [
    '/bin/sh /defcfg/boot.sh; echo RUN_RC=$?',
    'cat /defcfg/boot.log',
    'grep storage /proc/mounts',
    'ls -la /mnt/storage',
    'cat /sys/class/mtd/mtd9/name; cat /sys/class/mtd/mtd9/size',
]
for c in cmds:
    print('===', c, '===')
    print(run(t, c, marker='__VS__').decode('latin1', 'replace').replace('\r', '')[:1500])
t.close()
