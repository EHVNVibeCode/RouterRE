#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [('ubenv_orig.bin', '/tmp/ubenv_orig.bin'), ('wr_ubenv.elf', '/tmp/wenv.elf')]:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-80:])
print(cw('ls -l /tmp/ubenv_orig.bin /tmp/wenv.elf').decode('latin1', 'replace'))
r = cw('chmod +x /tmp/wenv.elf; sync; /tmp/wenv.elf; echo RC=$?; echo __END_$(echo CD)', tok='CD')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-500:])
for c in [
    'hexdump -C -s 0xC0000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xC0200 -n 32 /dev/mtd0',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace'))
t.close()
