#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /sys/class/block/mtdblock4/size 2>&1',
    'mount -t jffs2 /dev/mtdblock4 /mnt 2>&1; echo RC=$?',
    'df -k /mnt 2>&1',
    'mount | grep mtdblock4 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
