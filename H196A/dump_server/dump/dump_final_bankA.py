#!/usr/bin/env python3
"""Backup 128 MB main flash after hook install, in 16 MB segments (read-only)."""
import os
import subprocess
import sys
import time

HERE = r"Z:\VMShare\Router\H196A\dump_server"
BASE = r"Z:\VMShare\Router\H196A"
sys.path.insert(0, HERE)
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login
from make_dump_elf import build

HOST = '192.168.33.2'
ROUTER = '192.168.33.1'
HTTP = '192.168.33.2:8000'
SEG = 0x1000000
NSEG = 8
OUT = os.path.join(BASE, 'backups/router1/H196A_FINAL_bankA.bin')
PFX = 'fab'


def cw(t, cmd, tok='AB', wait=90):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


def run_segment(i):
    start = i * SEG
    port = 10200 + i
    elfname = '%s%d.elf' % (PFX, i)
    part = os.path.join(HERE, '%s%d.bin' % (PFX, i))
    blob = build(HOST, port, 'main', start=start, length=SEG)
    open(os.path.join(HERE, elfname), 'wb').write(blob)
    t = login(ROUTER, 'admin', '<password>')
    cw(t, 'rm -f /tmp/%s; wget -O /tmp/%s http://%s/%s 2>&1' % (elfname, elfname, HTTP, elfname))
    ls = cw(t, 'ls -l /tmp/%s' % elfname).decode('latin1', 'replace')
    if '%d' % len(blob) not in ls:
        print('  [%d] wget FAILED' % i, flush=True)
        t.close()
        return 0
    if os.path.exists(part):
        os.remove(part)
    r = subprocess.Popen([sys.executable, 'recv_tcp.py', part, str(port), hex(SEG)],
                         cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(0.6)
    t.send('chmod +x /tmp/%s; sync; /tmp/%s\n' % (elfname, elfname))
    try:
        r.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        r.kill()
        r.communicate()
    cw(t, 'rm -f /tmp/%s' % elfname, wait=20)
    t.close()
    return os.path.getsize(part) if os.path.exists(part) else 0


ok = True
for i in range(NSEG):
    got = 0
    for attempt in range(1, 5):
        got = run_segment(i)
        print('segment %d/%d attempt %d: %d / %d %s'
              % (i + 1, NSEG, attempt, got, SEG, 'OK' if got == SEG else 'retry'), flush=True)
        if got == SEG:
            break
        time.sleep(1)
    if got != SEG:
        ok = False
        print('segment %d FAILED' % i, flush=True)
        break

if ok:
    with open(OUT, 'wb') as o:
        for i in range(NSEG):
            with open(os.path.join(HERE, '%s%d.bin' % (PFX, i)), 'rb') as f:
                o.write(f.read())
    total = os.path.getsize(OUT)
    print('ASSEMBLED %s: %d bytes (0x%X) -> %s' % (OUT, total, total, total == 0x08000000), flush=True)
