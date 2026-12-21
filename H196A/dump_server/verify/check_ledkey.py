#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'for f in /proc/zte/ledkey_m/*; do echo "=== $f ==="; cat $f 2>&1; done',
    'ls -l /proc/zte/ledkey_m',
    'cat /proc/zte/verinfo/FwDescription',
]:
    print('===', c, '===')
    print(run(t, c, marker='__LK__').decode('latin1', 'replace').replace('\r', '')[:2000])
t.close()
