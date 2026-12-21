#!/usr/bin/env python3
"""Write invalid header CRC to bank A, verify readback. No reboot."""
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


for src, dst in [('hdrA_invalid.bin', '/tmp/hdr.bin'),
                 ('wr_hdrA_invalid.elf', '/tmp/wh.elf'),
                 ('rd_hdrA.elf', '/tmp/rh.elf')]:
    cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))

r = cw('chmod +x /tmp/wh.elf; sync; /tmp/wh.elf; echo RC=$?; echo __END_$(echo IA)', tok='IA')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-150:], flush=True)

part = os.path.join(HERE, 'hdrA_invalid_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9703', '0x20000'],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rh.elf; sync; /tmp/rh.elf', tok='AB')
out, _ = recv.communicate(timeout=120)
expected = open(os.path.join(HERE, 'hdrA_invalid.bin'), 'rb').read()
got = open(part, 'rb').read() if os.path.exists(part) else b''
print('READBACK equal=%s size=%#x %s' % (got == expected, len(got), out.strip()[-90:]), flush=True)
print('LIVE:', cw('hexdump -C -s 0x19601F0 -n 16 /dev/mtd0').decode('latin1', 'replace').replace('\r', '')[-120:], flush=True)
cw('rm -f /tmp/hdr.bin /tmp/wh.elf /tmp/rh.elf', wait=30)
t.close()
