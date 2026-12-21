#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cmd_wait(c, tok='AB', wait=180):
    # marker duoc tao luc chay -> khong trung voi dong echo cua lenh
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


FILES = [
    ('erase_cf.bin', '/tmp/erase_cf.bin'),
    ('wr_erase_cf.elf', '/tmp/w1.elf'),
    ('rootfs_block121_orig.bin', '/tmp/rootfs_block121_orig.bin'),
    ('wr_rootfs_orig.elf', '/tmp/w2.elf'),
]
for src, dst in FILES:
    r = cmd_wait('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src))
    print('GET', src, len(r))
print(cmd_wait('ls -l /tmp/erase_cf.bin /tmp/w1.elf /tmp/rootfs_block121_orig.bin /tmp/w2.elf').decode('latin1', 'replace'))

for elf in ['/tmp/w1.elf', '/tmp/w2.elf']:
    r = cmd_wait('chmod +x %s; sync; %s; echo RC=$?; echo __END_$(echo CD)' % (elf, elf), tok='CD')
    print('===', elf, '===')
    print(r.decode('latin1', 'replace').replace('\r', '')[-1200:])

for c in [
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xF268F4 -n 16 /dev/mtd8',
    'hexdump -C -s 0xF26990 -n 32 /dev/mtd8',
]:
    print('===', c, '===')
    print(cmd_wait(c).decode('latin1', 'replace'))
t.close()
