#!/usr/bin/env python3
"""Test mounting mtd9 (read-only) without changing boot.sh yet."""
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
cmds = [
    'mkdir -p /mnt/storage',
    'mount -t jffs2 -o ro /dev/mtdblock9 /mnt/storage 2>&1; echo RC=$?',
    'grep storage /proc/mounts',
    'ls -la /mnt/storage',
    'umount /mnt/storage 2>&1; echo RC=$?',
    'grep storage /proc/mounts',
]
for c in cmds:
    print('===', c, '===')
    print(run(t, c, marker='__MT__').decode('latin1', 'replace').replace('\r', '')[:1500])
t.close()
