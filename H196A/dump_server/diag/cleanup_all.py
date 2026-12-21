#!/usr/bin/env python3
"""Go bo cloudflared, hook RAM copy, khoi phuc rootfs ve ban goc."""
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')

# 1) Erase vung cloudflared 0x04800000 (0x5E0000 = 47 erase block)
print(run(t, 'wget -O /tmp/ec.bin http://192.168.33.2:8000/erase_cf.bin 2>&1').decode('latin1', 'replace'))
print(run(t, 'wget -O /tmp/w1.elf http://192.168.33.2:8000/wr_erase_cf.elf 2>&1').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/w1.elf').decode('latin1', 'replace'))
t.send('/tmp/w1.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 60:
    buf += t.read(0.5)
    if b'MARKEND' in buf:
        break
print('erase cf:', buf.decode('latin1', 'replace').replace('\r', ''))

# 2) Restore rootfs block 121 (xoa node inittab moi)
print(run(t, 'wget -O /tmp/rb.bin http://192.168.33.2:8000/rootfs_block121_orig.bin 2>&1').decode('latin1', 'replace'))
print(run(t, 'wget -O /tmp/w2.elf http://192.168.33.2:8000/wr_rootfs_orig.elf 2>&1').decode('latin1', 'replace'))
print(run(t, 'chmod +x /tmp/w2.elf').decode('latin1', 'replace'))
t.send('/tmp/w2.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 30:
    buf += t.read(0.5)
    if b'MARKEND' in buf:
        break
print('restore rootfs:', buf.decode('latin1', 'replace').replace('\r', ''))

# 3) Xoa file da them
for c in [
    'rm -f /defcfg/boot.sh /defcfg/cf_read.elf /defcfg/cf_read2.elf /defcfg/mtd4_patch.elf /defcfg/boot.log',
    'rm -f /tmp/cf /tmp/cforig /tmp/cfp /tmp/cfr.elf /tmp/cf_read.elf /tmp/cf_read2.elf /tmp/mr.elf /tmp/mp.elf',
]:
    print(run(t, c).decode('latin1', 'replace'))

# 4) Verify
for c in [
    'cat /proc/mtd',
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xF268F4 -n 16 /dev/mtd8',
    'ls -l /defcfg',
    'cat /etc/inittab',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2500])
t.close()
