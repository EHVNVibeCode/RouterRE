#!/usr/bin/env python3
"""Read-only RAM dump of the two candidate partition arrays via /dev/mem."""
import os
import subprocess
import sys
import time

HERE = r'Z:\VMShare\Router\H196A\dump_server'
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login
from make_dump_elf import build

t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=90):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


regions = [
    ('newarr', 0x40406000, 0x2000, 9700),    # virt 0xC0406000 (v3 array at 0x40406770)
    ('oldarr', 0x4043E000, 0x1000, 9701),    # virt 0xC043E000 (template)
    ('pool',   0x4046B000, 0x1000, 9702),    # virt 0xC046B000 (literal pool)
]
for name, phys, length, port in regions:
    elfname = 'ra_%s.elf' % name
    blob = build('192.168.33.2', port, 'main', dev_path='/dev/mem',
                 start=phys, length=length)
    open(os.path.join(HERE, elfname), 'wb').write(blob)
    cw(t, 'rm -f /tmp/%s; wget -O /tmp/%s http://192.168.33.2:8000/%s 2>&1'
       % (elfname, elfname, elfname))
    part = os.path.join(HERE, 'ra_%s.bin' % name)
    if os.path.exists(part):
        os.remove(part)
    recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, str(port), hex(length)],
                            cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(0.5)
    cw(t, 'chmod +x /tmp/%s; sync; /tmp/%s' % (elfname, elfname))
    out, _ = recv.communicate(timeout=90)
    size = os.path.getsize(part) if os.path.exists(part) else 0
    print('%-8s phys=%#x got=%#x %s' % (name, phys, size, out.strip().splitlines()[-1] if out else ''), flush=True)
    cw(t, 'rm -f /tmp/%s' % elfname, wait=20)

t.close()
