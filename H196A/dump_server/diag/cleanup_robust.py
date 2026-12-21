#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
t.send('stty -echo\n')
time.sleep(0.5)
t.read(0.5)

FILES = [
    ('erase_cf.bin', '/tmp/erase_cf.bin'),
    ('wr_erase_cf.elf', '/tmp/w1.elf'),
    ('rootfs_block121_orig.bin', '/tmp/rootfs_block121_orig.bin'),
    ('wr_rootfs_orig.elf', '/tmp/w2.elf'),
]
for src, dst in FILES:
    r = run(t, 'wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src))
    print('GET', src, '->', dst, r.decode('latin1', 'replace').strip().replace('\r', '')[-160:])
r = run(t, 'ls -l /tmp/erase_cf.bin /tmp/w1.elf /tmp/rootfs_block121_orig.bin /tmp/w2.elf')
print(r.decode('latin1', 'replace'))

# erase cloudflared region and restore rootfs block
for elf in ['/tmp/w1.elf', '/tmp/w2.elf']:
    r = run(t, 'chmod +x %s; sync; %s; echo RC=$?; echo ENDMARK' % (elf, elf))
    print('=== EXEC', elf, '===')
    print(r.decode('latin1', 'replace').replace('\r', '')[-1000:])

for c in [
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xF268F4 -n 16 /dev/mtd8',
    'hexdump -C -s 0xF26990 -n 32 /dev/mtd8',
    'cat /proc/mtd',
    'cat /etc/inittab',
    'ls -l /defcfg',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2200])
t.close()
