#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


FILES = [
    ('verA_orig.bin', '/tmp/verA_orig.bin'),
    ('wr_verA.elf', '/tmp/wv.elf'),
    ('blkA121_orig.bin', '/tmp/blkA121_orig.bin'),
    ('wr_blkA121.elf', '/tmp/wb.elf'),
]
for src, dst in FILES:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-80:])
print(cw('ls -l /tmp/verA_orig.bin /tmp/wv.elf /tmp/blkA121_orig.bin /tmp/wb.elf').decode('latin1', 'replace'))

for elf, tok in [('/tmp/wv.elf', 'CD'), ('/tmp/wb.elf', 'EF')]:
    r = cw('chmod +x %s; sync; %s; echo RC=$?; echo __END_$(echo %s)' % (elf, elf, tok), tok=tok)
    print('===', elf, '===')
    print(r.decode('latin1', 'replace').replace('\r', '')[-600:])

print(cw('rm -f /defcfg/boot.sh /defcfg/boot.log').decode('latin1', 'replace'))
for c in [
    'hexdump -C -s 0x1960090 -n 32 /dev/mtd0',
    'hexdump -C -s 0x19468F4 -n 16 /dev/mtd0',
    'ls -l /defcfg',
    'cat /proc/zte/verinfo/versionstates',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace')[:2000])
t.close()
