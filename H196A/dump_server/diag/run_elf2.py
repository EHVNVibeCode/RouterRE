#!/usr/bin/env python3
"""Chay ELF va doc output trong mot khoang thoi gian co dinh (khong dung marker)."""
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

elf = sys.argv[1] if len(sys.argv) > 1 else '/tmp/dm.elf'
wait = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
t = login('192.168.33.1', 'admin', '<password>')
t.send('stty -echo\n')
time.sleep(0.5)
t.read(0.5)
t.send(elf + '; echo RC=$?\n')
buf = b''
t0 = time.time()
while time.time() - t0 < wait:
    buf += t.read(0.5)
print('elapsed %.1fs, got %d bytes' % (time.time() - t0, len(buf)))
print(buf.decode('latin1', 'replace'))
t.close()
