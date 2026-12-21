#!/usr/bin/env python3
"""Upload va chay cac ELF chuan doan, in exit code."""
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for stage in ['open', 'socket', 'connect', 'read']:
    r = run(t, 'wget -O /tmp/dg.elf http://192.168.33.2:8000/diag_%s.elf 2>&1' % stage)
    t.send('chmod +x /tmp/dg.elf; /tmp/dg.elf; echo RC=$?; echo MARKEND\n')
    buf = b''
    t0 = time.time()
    while time.time() - t0 < 6:
        buf += t.read(0.4)
    text = buf.decode('latin1', 'replace').replace('\r', '')
    print('%-8s -> %s' % (stage, text.strip()))
t.close()
