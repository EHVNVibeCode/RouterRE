#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /etc/rc 2>&1',
    'cat /etc/init.norm 2>&1',
    'ls -la /defcfg 2>&1',
    'ls -la /etc/rc.d /etc/init.d 2>&1',
    'grep -n "defcfg\\|usercfg\\|boot.sh\\|/bin/sh" /etc/rc /etc/init.norm 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:7000])
t.close()
