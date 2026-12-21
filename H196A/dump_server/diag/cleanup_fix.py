#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')

def runelf(path, wait=60):
    t.send('%s; echo RC=$?; echo ENDMARK\n' % path)
    buf = b''
    t0 = time.time()
    while time.time() - t0 < wait:
        buf += t.read(0.5)
        if b'ENDMARK' in buf:
            break
    return buf.decode('latin1', 'replace').replace('\r', '')

# erase cloudflared region - source path must match ELF: /tmp/erase_cf.bin
print(run(t, 'wget -O /tmp/erase_cf.bin http://192.168.33.2:8000/erase_cf.bin 2>&1').decode('latin1', 'replace'))
print(run(t, 'ls -l /tmp/erase_cf.bin').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/w1.elf').decode('latin1', 'replace'))
print('erase:', runelf('/tmp/w1.elf'))

# restore rootfs block - source path /tmp/rootfs_block121_orig.bin
print(run(t, 'wget -O /tmp/rootfs_block121_orig.bin http://192.168.33.2:8000/rootfs_block121_orig.bin 2>&1').decode('latin1', 'replace'))
print(run(t, 'ls -l /tmp/rootfs_block121_orig.bin').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/w2.elf').decode('latin1', 'replace'))
print('restore:', runelf('/tmp/w2.elf'))

for c in [
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xF268F4 -n 16 /dev/mtd8',
    'hexdump -C -s 0xF26990 -n 32 /dev/mtd8',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
