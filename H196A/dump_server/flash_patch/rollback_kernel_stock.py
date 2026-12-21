#!/usr/bin/env python3
"""Roll bank A kernel back to stock-with-hook; verify byte-for-byte. No reboot."""
import os
import subprocess
import sys
import time

HERE = r'Z:\VMShare\Router\H196A\dump_server'
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=300):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [('mtd6_stock_with_hook.bin', '/tmp/kernA.bin'),
                 ('wr_kernA.elf', '/tmp/wkA.elf'),
                 ('rd_kernA.elf', '/tmp/rkA.elf')]:
    r = cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
    print('GET %-28s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-60:]), flush=True)
r = cw('chmod +x /tmp/wkA.elf; sync; /tmp/wkA.elf; echo RC=$?; echo __END_$(echo R1)', tok='R1', wait=300)
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-200:], flush=True)

part = os.path.join(HERE, 'rollback_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9600', hex(0x320000)],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rkA.elf; sync; /tmp/rkA.elf', tok='AB', wait=300)
out, _ = recv.communicate(timeout=180)
print('RECV:', out.strip()[-160:], flush=True)
expected = open(os.path.join(HERE, 'mtd6_stock_with_hook.bin'), 'rb').read()
got = open(part, 'rb').read() if os.path.exists(part) else b''
print('READBACK equal=%s (%#x bytes)' % (got == expected, len(got)), flush=True)
cw('rm -f /tmp/kernA.bin /tmp/wkA.elf /tmp/rkA.elf', wait=30)
t.close()
