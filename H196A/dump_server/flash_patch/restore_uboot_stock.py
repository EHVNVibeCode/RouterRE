#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [('uboot_stock.bin', '/tmp/ubs.bin'), ('wr_ub_stock.elf', '/tmp/wu.elf')]:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-80:])
print(cw('ls -l /tmp/ubs.bin /tmp/wu.elf').decode('latin1', 'replace'))
r = cw('chmod +x /tmp/wu.elf; sync; /tmp/wu.elf; echo RC=$?; echo __END_$(echo CD)', tok='CD')
print('FLASH:', r.decode('latin1', 'replace').replace('\r', '')[-500:])
for c in [
    'hexdump -C -s 0x202d4 -n 32 /dev/mtd1',
    'hexdump -C -s 0x5ded4 -n 16 /dev/mtd1',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace'))
t.close()
