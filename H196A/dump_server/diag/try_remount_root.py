#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'mount -o remount,rw / 2>&1; echo RC=$?',
    'mount | grep "on / " 2>&1',
    'touch /etc/.rwtest 2>&1; echo RC=$?; ls -l /etc/.rwtest 2>&1; rm -f /etc/.rwtest',
    'df -k / 2>&1',
    'grep -n inittab /etc/inittab 2>&1; cat /etc/inittab',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
