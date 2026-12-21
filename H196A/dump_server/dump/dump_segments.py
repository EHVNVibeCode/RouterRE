#!/usr/bin/env python3
"""Dump spare H196A flash in 16 MB segments, retrying each segment on failure."""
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

HOST = '192.168.55.2'          # PC Wi-Fi IP
ROUTER = '192.168.55.1'
HTTP = '192.168.55.2:8000'
SEG = 0x1000000                # 16 MB
NSEG = 0x08000000 // SEG       # 8
OUT = r'Z:\VMShare\Router\H196A\backups/router2/H196A_55_mtd0_main.bin'


def cw(t, cmd, tok='AB', wait=90):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


def run_segment(i):
    start = i * SEG
    port = 9100 + i
    elfname = 'seg%d.elf' % i
    part = os.path.join(HERE, 'seg%d.bin' % i)
    blob = build(HOST, port, 'main', start=start, length=SEG)
    open(os.path.join(HERE, elfname), 'wb').write(blob)

    t = login(ROUTER, 'admin', '<password>')
    cw(t, 'rm -f /tmp/%s; wget -O /tmp/%s http://%s/%s 2>&1' % (elfname, elfname, HTTP, elfname))
    ls = cw(t, 'ls -l /tmp/%s' % elfname).decode('latin1', 'replace')
    if '%d' % len(blob) not in ls:
        print('  [%d] wget FAILED: %s' % (i, ls[-200:]), flush=True)
        t.close()
        return 0, 'wget failed'

    if os.path.exists(part):
        os.remove(part)
    r = subprocess.Popen([sys.executable, 'recv_tcp.py', part, str(port), hex(SEG)],
                         cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True)
    time.sleep(0.6)            # let receiver listen before ELF connects
    t.send('chmod +x /tmp/%s; sync; /tmp/%s\n' % (elfname, elfname))
    try:
        out, _ = r.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        r.kill()
        out, _ = r.communicate()
    cw(t, 'rm -f /tmp/%s' % elfname, wait=20)
    t.close()

    size = os.path.getsize(part) if os.path.exists(part) else 0
    return size, out or ''


ok = True
for i in range(NSEG):
    got = 0
    for attempt in range(1, 5):
        size, out = run_segment(i)
        got = size
        print('segment %d/%d attempt %d: %d / %d bytes (0x%X) %s'
              % (i + 1, NSEG, attempt, size, SEG, size,
                 'OK' if size == SEG else 'retry'), flush=True)
        if size == SEG:
            break
        time.sleep(1)
    if got != SEG:
        print('segment %d FAILED after retries' % i, flush=True)
        ok = False
        break

if ok:
    with open(OUT, 'wb') as o:
        for i in range(NSEG):
            with open(os.path.join(HERE, 'seg%d.bin' % i), 'rb') as f:
                o.write(f.read())
    total = os.path.getsize(OUT)
    print('ASSEMBLED %s: %d bytes (0x%X), expected 0x08000000 -> %s'
          % (OUT, total, total, total == 0x08000000), flush=True)
else:
    print('incomplete; existing partial file left untouched', flush=True)
