#!/usr/bin/env python3
"""Read-only: partition offsets + boot bank indicator."""
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
cmds = [
    'for i in 0 1 2 3 4 5 6 7 8 9; do echo -n "mtd$i "; cat /sys/class/mtd/mtd$i/offset; done',
    'cat /proc/cmdline',
    'cat /defcfg/boot.log',
]
for c in cmds:
    print('===', c, '===')
    print(run(t, c, marker='__BK__').decode('latin1', 'replace').replace('\r', '')[:2000])
t.close()
