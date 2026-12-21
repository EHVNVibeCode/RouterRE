#!/usr/bin/env python3
"""Write the known-good bank-B U-Boot env to 0xC0000 and verify readback. No reboot."""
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


for src, dst in [('env_bankB.bin', '/tmp/envB.bin'),
                 ('wr_envB.elf', '/tmp/we.elf'),
                 ('rd_envB.elf', '/tmp/re.elf')]:
    r = cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
    print('GET %-16s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-50:]), flush=True)

print('LS:', cw('ls -l /tmp/envB.bin /tmp/we.elf /tmp/re.elf').decode('latin1', 'replace').replace('\r', '')[-200:], flush=True)
r = cw('chmod +x /tmp/we.elf; sync; /tmp/we.elf; echo RC=$?; echo __END_$(echo EB)', tok='EB')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-150:], flush=True)

part = os.path.join(HERE, 'envB_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9702', '0x1000'],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/re.elf; sync; /tmp/re.elf', tok='AB')
out, _ = recv.communicate(timeout=120)
expected = open(os.path.join(HERE, 'env_bankB.bin'), 'rb').read()
got = open(part, 'rb').read() if os.path.exists(part) else b''
print('READBACK size=%#x expected=%#x equal=%s %s' %
      (len(got), len(expected), got == expected, out.strip()[-90:]), flush=True)
if got:
    i = got.find(b'versioninfo=')
    print('live versioninfo:', got[i:got.find(b'\x00', i)].decode(), flush=True)

print('HEADER:', cw('hexdump -C -s 0xC0000 -n 16 /dev/mtd0').decode('latin1', 'replace').replace('\r', '')[-120:], flush=True)
cw('rm -f /tmp/envB.bin /tmp/we.elf /tmp/re.elf', wait=30)
t.close()
