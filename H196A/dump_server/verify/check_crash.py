#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'grep -m1 -A2 Processor /proc/cpuinfo 2>&1',
    'grep -m1 Features /proc/cpuinfo 2>&1',
    '/tmp/cforig --version 2>&1; echo DONE',
    'cat /proc/kmsg 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c, ).decode('latin1', 'replace')[:4000])
t.close()
