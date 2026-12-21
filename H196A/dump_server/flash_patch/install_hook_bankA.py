#!/usr/bin/env python3
"""Install the CRC-neutral inittab hook into bank A rootfs block at 0x1940000.
Readback is compared byte-for-byte. No kernel patch, no reboot."""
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


def wget(src, dst):
    r = cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
    print('GET %-28s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-70:]), flush=True)


for src, dst in [
    ('rootfs_hook_crcneutral.bin', '/tmp/hookA.bin'),
    ('wr_hookA.elf', '/tmp/whA.elf'),
    ('rd_hookA.elf', '/tmp/rdA.elf'),
    ('boot.sh', '/defcfg/boot.sh'),
]:
    wget(src, dst)
print('LS:', cw('ls -l /tmp/hookA.bin /tmp/whA.elf /tmp/rdA.elf /defcfg/boot.sh')
      .decode('latin1', 'replace').replace('\r', '')[-300:], flush=True)
print('boot.sh:', cw('cat /defcfg/boot.sh').decode('latin1', 'replace').replace('\r', '')[-250:], flush=True)

# ---- write block ----
r = cw('chmod +x /tmp/whA.elf; chmod +x /defcfg/boot.sh; sync; /tmp/whA.elf; '
       'echo RC=$?; echo __END_$(echo H1)', tok='H1', wait=180)
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-300:], flush=True)

# ---- readback via TCP ----
part = os.path.join(HERE, 'hook_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9400', hex(0x20000)],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
r = cw('chmod +x /tmp/rdA.elf; sync; /tmp/rdA.elf', tok='AB', wait=180)
out, _ = recv.communicate(timeout=120)
print('RECV:', out.strip()[-200:], flush=True)
expected = open(os.path.join(HERE, 'rootfs_hook_crcneutral.bin'), 'rb').read()
got = open(part, 'rb').read() if os.path.exists(part) else b''
print('READBACK size=%#x expected=%#x equal=%s' % (len(got), len(expected), got == expected), flush=True)
if got != expected:
    d = [i for i in range(min(len(got), len(expected))) if got[i] != expected[i]]
    print('  first diffs:', [hex(x) for x in d[:12]], flush=True)

cw('rm -f /tmp/hookA.bin /tmp/whA.elf /tmp/rdA.elf', wait=30)
t.close()
