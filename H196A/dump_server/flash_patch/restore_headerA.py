#!/usr/bin/env python3
"""Restore bank A header block (both kernel CRC and header CRC) while booted on bank B."""
import os
import subprocess
import sys
import time

HERE = r'Z:\VMShare\Router\H196A\dump_server'
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


print('=== before: bank B offsets ===', flush=True)
print(cw('for i in 6 7 8 9; do echo -n "mtd$i off="; cat /sys/class/mtd/mtd$i/offset; done').decode('latin1', 'replace').replace('\r', '')[-250:], flush=True)
print(cw('hexdump -C -s 0xC0200 -n 48 /dev/mtd0').decode('latin1', 'replace').replace('\r', '')[-250:], flush=True)

for src, dst in [('hdrA_restore.bin', '/tmp/hdr.bin'),
                 ('wr_hdrA_restore.elf', '/tmp/wh.elf'),
                 ('rd_hdrA.elf', '/tmp/rh.elf')]:
    cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))

r = cw('chmod +x /tmp/wh.elf; sync; /tmp/wh.elf; echo RC=$?; echo __END_$(echo RA)', tok='RA')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-140:], flush=True)

part = os.path.join(HERE, 'hdrA_restore_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9703', '0x20000'],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rh.elf; sync; /tmp/rh.elf', tok='AB')
out, _ = recv.communicate(timeout=120)
got = open(part, 'rb').read() if os.path.exists(part) else b''
exp = open(os.path.join(HERE, 'hdrA_restore.bin'), 'rb').read()
print('READBACK equal=%s %s' % (got == exp, out.strip()[-80:]), flush=True)

for c in ['hexdump -C -s 0x196003C -n 4 /dev/mtd0',
          'hexdump -C -s 0x19601F0 -n 16 /dev/mtd0',
          'cat /proc/zte/verinfo/versionstates']:
    print('===', c, '===', flush=True)
    txt = cw(c, wait=60).decode('latin1', 'replace').replace('\r', '')
    print(txt[:1200], flush=True)

cw('rm -f /tmp/hdr.bin /tmp/wh.elf /tmp/rh.elf', wait=30)
t.close()
