#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


print(cw('wget -O /tmp/erase_cf.bin http://192.168.33.2:8000/erase_cf.bin 2>&1').decode('latin1', 'replace')[-150:])
print(cw('ls -l /tmp/erase_cf.bin /tmp/we.elf').decode('latin1', 'replace'))
print('ERASE:', cw('chmod +x /tmp/we.elf; sync; /tmp/we.elf; echo RC=$?', tok='CD').decode('latin1', 'replace').replace('\r', '')[-500:])
for c in [
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0x04820000 -n 16 /dev/mtd0',
    'hexdump -C -s 0x0485C000 -n 16 /dev/mtd0',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace'))
t.close()
