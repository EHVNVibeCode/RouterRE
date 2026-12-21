#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [
    ('rootfs_hook_cipher.bin', '/tmp/rootfs_hook_cipher.bin'),
    ('wr_hook.elf', '/tmp/wh.elf'),
    ('boot.sh', '/defcfg/boot.sh'),
]:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-80:])
print(cw('ls -l /tmp/rootfs_hook_cipher.bin /tmp/wh.elf /defcfg/boot.sh').decode('latin1', 'replace'))

r = cw('chmod +x /tmp/wh.elf; chmod +x /defcfg/boot.sh; sync; /tmp/wh.elf; echo RC=$?; echo __END_$(echo CD)', tok='CD')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-500:])

for c in [
    'hexdump -C -s 0xF268F4 -n 16 /dev/mtd8',
    'hexdump -C -s 0xF26990 -n 32 /dev/mtd8',
    'cat /defcfg/boot.sh',
    'cat /proc/zte/verinfo/versionstates',
]:
    print('===', c, '===')
    out = cw(c).decode('latin1', 'replace')
    if 'versionstates' in c:
        out = '\n'.join(l for l in out.splitlines() if 'BootStart' in l or 'IsBad' in l)
    print(out[:1500])
t.close()
