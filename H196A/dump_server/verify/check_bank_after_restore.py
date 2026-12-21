#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/zte/verinfo/versionstates',
    'cat /proc/zte/verinfo/softVersion',
    'cat /proc/mtd',
    'cat /etc/inittab',
    'ls -l /defcfg/boot.sh /defcfg/boot.log 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2200])
t.close()
