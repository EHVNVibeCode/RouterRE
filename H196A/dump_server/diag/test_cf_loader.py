#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'hexdump -C -n 32 /dev/mtd4',
    'wget -O /tmp/cfr.elf http://192.168.33.2:8000/cf_read.elf 2>&1',
    'chmod +x /tmp/cfr.elf',
]:
    print(run(t, c).decode('latin1', 'replace'))
t.send('/tmp/cfr.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 30:
    buf += t.read(0.4)
print('read RC:', buf.decode('latin1', 'replace').replace('\r', ''))
for c in [
    'ls -l /tmp/cf',
    'hexdump -C -n 16 /tmp/cf',
    'chmod +x /tmp/cf; /tmp/cf --version 2>&1; echo RC=$?',
]:
    print(run(t, c, ).decode('latin1', 'replace')[:3000])
t.close()
