#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


# 1) giai phong /tmp
print(cw('rm -f /tmp/ram8.bin /tmp/memtest.bin /tmp/erase_cf.bin /tmp/rootfs_block121_orig.bin /tmp/cf /tmp/cforig /tmp/cfp /tmp/cfr.elf /tmp/cf_read.elf /tmp/cf_read2.elf /tmp/mr.elf /tmp/mp.elf /tmp/dg.elf /tmp/dm.elf /tmp/do.elf /tmp/d8.elf').decode('latin1', 'replace')[-400:])
print(cw('df -k /tmp').decode('latin1', 'replace'))

# 2) upload file erase + ELF, kiem tra size that
for src, dst in [('erase_cf.bin', '/tmp/ecf.bin'), ('wr_erase_cf.elf', '/tmp/we.elf')]:
    r = cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src))
    print('GET', src, r.decode('latin1', 'replace')[-120:])
print(cw('ls -l /tmp/ecf.bin /tmp/we.elf').decode('latin1', 'replace'))

# 3) xoa vung cloudflared
r = cw('chmod +x /tmp/we.elf; sync; /tmp/we.elf; echo RC=$?', tok='CD')
print('ERASE:', r.decode('latin1', 'replace').replace('\r', '')[-600:])

# 4) cap nhat boot.sh bo entry cloudflared
r = cw('wget -O /defcfg/boot.sh http://192.168.33.2:8000/boot_nocf.sh 2>&1')
print('BOOTSH:', r.decode('latin1', 'replace')[-150:])

for c in [
    'hexdump -C -s 0x04800000 -n 16 /dev/mtd0',
    'hexdump -C -s 0x04820000 -n 16 /dev/mtd0',
    'cat /defcfg/boot.sh',
    'ls -l /defcfg',
    'cat /proc/mtd',
    'df -k /tmp',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace')[:1800])
t.close()
