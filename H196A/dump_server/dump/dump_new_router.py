#!/usr/bin/env python3
"""Dump /dev/mtd0 (128 MB) from the spare H196A at 192.168.55.1."""
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

ROUTER = '192.168.55.1'
PC = '192.168.55.2'
t = login(ROUTER, 'admin', '<password>')
print('logged in as', t.banner.decode('latin1', 'replace').strip().splitlines()[-1], flush=True)


def cw(cmd, tok='AB', wait=120):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


print('GET:', cw('rm -f /tmp/dm.elf; wget -O /tmp/dm.elf http://%s:8000/dump_main_55.elf 2>&1' % PC)
      .decode('latin1', 'replace').replace('\r', '')[-300:], flush=True)
print('LS:', cw('ls -l /tmp/dm.elf').decode('latin1', 'replace').replace('\r', '')[-200:], flush=True)

# ELF blocks until streaming finishes, then exits with RC=0
t.send('chmod +x /tmp/dm.elf; sync; /tmp/dm.elf; echo RC=$?; echo DUMPDONE_XY\n')
buf = b''
t0 = time.time()
saw = False
while time.time() - t0 < 240:
    chunk = t.read(0.5)
    if chunk:
        buf += chunk
    if b'DUMPDONE_XY' in buf and not saw:
        saw = True
        t1 = time.time()
    if saw and time.time() - t1 > 3:
        break
print('RUN:', buf.decode('latin1', 'replace').replace('\r', '')[-600:], flush=True)
t.close()
print('telnet closed', flush=True)
