#!/usr/bin/env python3
"""Retry dump on spare router; capture the ELF exit code correctly."""
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.55.1', 'admin', '<password>')
print('logged in', flush=True)
# ELF already uploaded; run it (close stdin so wget/telnet noise is gone)
t.send('chmod +x /tmp/dm.elf; sync; /tmp/dm.elf; echo RC=$?; echo DUMPDONE_XY\n')
time.sleep(7)                      # let echo + run output accumulate
buf = t.read(2.0)                 # flush buffered output
t0 = time.time()
while b'DUMPDONE_XY' not in buf and time.time() - t0 < 180:
    chunk = t.read(1.0)
    if chunk:
        buf += chunk
txt = buf.decode('latin1', 'replace').replace('\r', '')
print('--- output tail ---')
print(txt[-800:])
for line in txt.splitlines():
    if 'RC=' in line:
        print('EXIT:', line.strip())
t.close()
