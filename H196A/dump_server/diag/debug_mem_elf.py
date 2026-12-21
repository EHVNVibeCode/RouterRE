#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')

def cw(cmd, tok='AB', wait=60):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)

print('LS:', cw('ls -l /tmp/ra.elf').decode('latin1', 'replace').replace('\r', '')[-150:])
r = cw('chmod +x /tmp/ra.elf; sync; /tmp/ra.elf; echo RC=$?; echo __END_$(echo Q2)', tok='Q2', wait=60)
txt = r.decode('latin1', 'replace').replace('\r', '')
print('RUN:', txt[-400:])
for line in txt.splitlines():
    if 'RC=' in line:
        print('EXIT:', line.strip())
t.close()
