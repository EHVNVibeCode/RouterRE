#!/usr/bin/env python3
"""Zero bank-B kernel CRC field, verify readback. No reboot."""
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


for src, dst in [('hdrB_badkcrc.bin', '/tmp/hdr.bin'),
                 ('wr_hdrB_badkcrc.elf', '/tmp/wb.elf'),
                 ('rd_hdrB.elf', '/tmp/rb.elf')]:
    cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))

r = cw('chmod +x /tmp/wb.elf; sync; /tmp/wb.elf; echo RC=$?; echo __END_$(echo IB)', tok='IB')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-140:], flush=True)

part = os.path.join(HERE, 'hdrB_badkcrc_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9704', '0x20000'],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rb.elf; sync; /tmp/rb.elf', tok='AB')
out, _ = recv.communicate(timeout=120)
got = open(part, 'rb').read() if os.path.exists(part) else b''
exp = open(os.path.join(HERE, 'hdrB_badkcrc.bin'), 'rb').read()
print('READBACK equal=%s %s' % (got == exp, out.strip()[-80:]), flush=True)
print('LIVE:', cw('hexdump -C -s 0x326003C -n 4 /dev/mtd0').decode('latin1', 'replace').replace('\r', '')[-110:], flush=True)
cw('rm -f /tmp/hdr.bin /tmp/wb.elf /tmp/rb.elf', wait=30)
t.close()
