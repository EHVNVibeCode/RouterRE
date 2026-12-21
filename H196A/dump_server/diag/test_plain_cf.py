#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'ls -l /var/cfp 2>&1',
    'chmod +x /var/cfp 2>&1',
    '/var/cfp --version 2>&1; echo DONE',
]:
    print('=== ' + c + ' ===')
    print(run(t, c, ).decode('latin1', 'replace')[:3000])
t.close()
