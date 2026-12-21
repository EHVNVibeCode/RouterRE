#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')
print(t.read(1))
t.send('rm -f /tmp/dm.elf; wget -O /tmp/dm.elf http://192.168.33.2:8000/dump_main.elf; echo GETDONE\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 30:
    buf += t.read(0.5)
    if b'GETDONE' in buf:
        break
print('wget:', buf.decode('latin1', 'replace')[-200:])
t.send('ls -l /tmp/dm.elf; chmod +x /tmp/dm.elf; sync; /tmp/dm.elf; echo RC=$?; echo DUMPDONE\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 90:
    buf += t.read(0.5)
    if b'DUMPDONE' in buf:
        break
print('dump:', buf.decode('latin1', 'replace')[-500:])
t.close()
