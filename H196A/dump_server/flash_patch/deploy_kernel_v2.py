#!/usr/bin/env python3
"""Deploy verified v2 kernel to bank A and read it back byte-for-byte. No reboot."""
import os
import re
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


def ph(txt):
    hx = ''
    for line in txt.replace('\r', '').splitlines():
        p = line.strip().split()
        if p and re.fullmatch(r'[0-9a-fA-F]{8}', p[0]):
            hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-fA-F]{2}', x))
    return bytes.fromhex(hx)


for src, dst in [
    ('mtd6_new_v2.bin', '/tmp/kernA.bin'),
    ('wr_kernA.elf', '/tmp/wkA.elf'),
    ('rd_kernA.elf', '/tmp/rkA.elf'),
]:
    r = cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
    print('GET %-20s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-70:]), flush=True)
print('LS:', cw('ls -l /tmp/kernA.bin /tmp/wkA.elf /tmp/rkA.elf')
      .decode('latin1', 'replace').replace('\r', '')[-250:], flush=True)

r = cw('chmod +x /tmp/wkA.elf; sync; /tmp/wkA.elf; echo RC=$?; echo __END_$(echo K1)', tok='K1', wait=300)
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-300:], flush=True)

part = os.path.join(HERE, 'kern_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9600', hex(0x320000)],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rkA.elf; sync; /tmp/rkA.elf', tok='AB', wait=300)
out, _ = recv.communicate(timeout=180)
print('RECV:', out.strip()[-200:], flush=True)

expected = open(os.path.join(HERE, 'mtd6_new_v2.bin'), 'rb').read()
got = open(part, 'rb').read() if os.path.exists(part) else b''
print('READBACK size=%#x expected=%#x equal=%s' % (len(got), len(expected), got == expected), flush=True)
if got != expected:
    d = [i for i in range(min(len(got), len(expected))) if got[i] != expected[i]]
    print('  first diffs:', [hex(x) for x in d[:12]], flush=True)

print('=== live key bytes ===', flush=True)
for off, n in [(0x700020, 16), (0xA00360, 16), (0xA01CF0, 16)]:
    print('%#x: %s' % (off, ph(cw('hexdump -C -s %d -n %d /dev/mtd0' % (off, n))
                               .decode('latin1', 'replace')).hex(' ')), flush=True)
print('version hdr:', ph(cw('hexdump -C -s 0x196003C -n 16 /dev/mtd0')
                         .decode('latin1', 'replace')).hex(' '), flush=True)
print('versionstates:', flush=True)
print(cw('cat /proc/zte/verinfo/versionstates')
      .decode('latin1', 'replace').replace('\r', '')[-700:], flush=True)
cw('rm -f /tmp/kernA.bin /tmp/wkA.elf /tmp/rkA.elf', wait=30)
t.close()
