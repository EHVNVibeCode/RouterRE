#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
# restore mtd4
print(run(t, 'wget -O /tmp/mr.elf http://192.168.33.2:8000/mtd4_restore.elf 2>&1').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/mr.elf').decode('latin1', 'replace'))
t.send('/tmp/mr.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 8:
    buf += t.read(0.4)
print('restore:', buf.decode('latin1', 'replace').replace('\r', ''))
print(run(t, 'cat /proc/mtd').decode('latin1', 'replace'))
# remount usercfg to check original data still there
print(run(t, 'mount -t jffs2 /dev/mtdblock4 /usercfg 2>&1; echo RC=$?; ls -l /usercfg | head -20 2>/dev/null || ls -l /usercfg').decode('latin1', 'replace')[:2500])
# upload new loader + boot.sh
print(run(t, 'wget -O /defcfg/cf_read2.elf http://192.168.33.2:8000/cf_read2.elf 2>&1').decode('latin1', 'replace'))
print(run(t, 'ls -l /defcfg/cf_read2.elf').decode('latin1', 'replace')[:600])
t.close()
