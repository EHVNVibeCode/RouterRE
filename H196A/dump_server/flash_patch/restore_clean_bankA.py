#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(c, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (c, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


FILES = [
    ('blkA121_orig.bin', '/tmp/blkA121_orig.bin'),
    ('wr_blkA121.elf', '/tmp/w1.elf'),
    ('verA_orig.bin', '/tmp/verA_orig.bin'),
    ('wr_verA.elf', '/tmp/w2.elf'),
    ('ubenv_orig.bin', '/tmp/ubenv_orig.bin'),
    ('wr_ubenv.elf', '/tmp/w3.elf'),
]
for src, dst in FILES:
    print('GET', src, cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src)).decode('latin1', 'replace')[-70:])
print(cw('ls -l /tmp/blkA121_orig.bin /tmp/w1.elf /tmp/verA_orig.bin /tmp/w2.elf /tmp/ubenv_orig.bin /tmp/w3.elf').decode('latin1', 'replace'))

for elf, tok in [('/tmp/w1.elf', 'CD'), ('/tmp/w2.elf', 'EF'), ('/tmp/w3.elf', 'GH')]:
    r = cw('chmod +x %s; sync; %s; echo RC=$?; echo __END_$(echo %s)' % (elf, elf, tok), tok=tok)
    print(elf, ':', r.decode('latin1', 'replace').replace('\r', '')[-260:])

print(cw('rm -f /defcfg/boot.sh /defcfg/boot.log').decode('latin1', 'replace')[-200:])
for c in [
    'hexdump -C -s 0xC0200 -n 32 /dev/mtd0',
    'hexdump -C -s 0x19468F0 -n 16 /dev/mtd0',
    'hexdump -C -s 0x1960090 -n 16 /dev/mtd0',
    'ls -l /defcfg/boot.sh /defcfg/boot.log 2>&1',
]:
    print('===', c, '===')
    print(cw(c).decode('latin1', 'replace')[:900])
t.close()
