#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
print(run(t, 'umount /usercfg 2>&1; echo UMOUNT_RC=$?').decode('latin1', 'replace'))
print(run(t, 'wget -O /tmp/mp.elf http://192.168.33.2:8000/mtd4_patch.elf 2>&1').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/mp.elf').decode('latin1', 'replace'))
t.send('/tmp/mp.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 10:
    buf += t.read(0.4)
print(buf.decode('latin1', 'replace').replace('\r', ''))
print(run(t, 'cat /proc/mtd').decode('latin1', 'replace'))
print(run(t, 'hexdump -C -s 0x46905000 -n 16 /dev/mem; echo ---; hexdump -C -s 0x46905258 -n 16 /dev/mem').decode('latin1', 'replace'))
t.close()
