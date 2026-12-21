#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=300):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


# free /tmp first (ram dump leftovers)
print('CLEAN1:', cw('rm -f /tmp/kr.elf /tmp/pkr.elf /tmp/kr.bin /tmp/mtd6_new.bin /tmp/wk.elf; echo done').decode('latin1', 'replace')[-80:])
for src, dst in [('mtd6_new.bin', '/tmp/mtd6_new.bin'), ('wr_kern.elf', '/tmp/wk.elf')]:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-70:])
print(cw('ls -l /tmp/mtd6_new.bin /tmp/wk.elf; df -h /tmp').decode('latin1', 'replace'))
r = cw('chmod +x /tmp/wk.elf; sync; /tmp/wk.elf; echo RC=$?; echo __END_$(echo CD)', tok='CD')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-300:])
for c in [
    'hexdump -C -s 0x700020 -n 32 /dev/mtd0',
    'hexdump -C -s 0x9FFEA0 -n 32 /dev/mtd0',
    'hexdump -C -s 0xA01CF0 -n 16 /dev/mtd0',
    'hexdump -C -s 0x196003C -n 4 /dev/mtd0',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace')[:700])
t.close()
