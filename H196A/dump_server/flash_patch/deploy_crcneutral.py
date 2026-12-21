#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [
    ('rootfs_hook_crcneutral.bin', '/tmp/rfcn.bin'),
    ('wr_cn.elf', '/tmp/wcn.elf'),
    ('boot.sh', '/defcfg/boot.sh'),
]:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-70:])

print(cw('ls -l /tmp/rfcn.bin /tmp/wcn.elf /defcfg/boot.sh').decode('latin1', 'replace'))
r = cw('chmod +x /tmp/wcn.elf; chmod +x /defcfg/boot.sh; sync; /tmp/wcn.elf; echo RC=$?; echo __END_$(echo CD)', tok='CD')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-300:])

for c in [
    'hexdump -C -s 0xF2698F -n 32 /dev/mtd8',
    'hexdump -C -s 0xF3FFF0 -n 16 /dev/mtd8',
    'hexdump -C -s 0x1960048 -n 4 /dev/mtd0',
    'cat /proc/zte/verinfo/versionstates',
]:
    print('===', c, '===')
    out = cw(c).decode('latin1', 'replace')
    if 'versionstates' in c:
        out = '\n'.join(l for l in out.splitlines() if 'BootStart' in l or 'IsBad' in l)
    print(out[:1200])
t.close()
