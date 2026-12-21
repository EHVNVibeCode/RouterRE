#!/usr/bin/env python3
"""Patch bank B kernel + rootfs hook, verify each readback byte-for-byte."""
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


def get(src, dst):
    r = cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
    print('GET %-18s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-55:]), flush=True)


def readback(name, port, length, expected, tok):
    part = os.path.join(HERE, name + '_readback.bin')
    if os.path.exists(part):
        os.remove(part)
    recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, str(port), hex(length)],
                            cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(0.7)
    cw('chmod +x /tmp/rd.elf; sync; /tmp/rd.elf', tok='AB', wait=300)
    out, _ = recv.communicate(timeout=180)
    got = open(part, 'rb').read() if os.path.exists(part) else b''
    print('RECV %-10s size=%#x expected=%#x equal=%s %s' %
          (name, len(got), len(expected), got == expected, out.strip()[-90:]), flush=True)
    if got != expected:
        d = [i for i in range(min(len(got), len(expected))) if got[i] != expected[i]]
        print('  first diffs:', [hex(x) for x in d[:12]], flush=True)
    return got == expected


ok = True
# ---- kernel B ----
for src, dst in [('mtd6_new_v5.bin', '/tmp/kernB.bin'),
                 ('wr_kernB.elf', '/tmp/wr.elf'),
                 ('rd_kernB.elf', '/tmp/rd.elf')]:
    get(src, dst)
r = cw('chmod +x /tmp/wr.elf; sync; /tmp/wr.elf; echo RC=$?; echo __END_$(echo KB)', tok='KB', wait=300)
print('WRITE kernelB:', r.decode('latin1', 'replace').replace('\r', '')[-150:], flush=True)
ok &= readback('kernelB', 9700, 0x320000,
               open(os.path.join(HERE, 'mtd6_new_v5.bin'), 'rb').read(), 'KB')

# ---- rootfs hook B ----
for src, dst in [('rootfs_hook_crcneutral.bin', '/tmp/hookB.bin'),
                 ('wr_hookB.elf', '/tmp/wr.elf'),
                 ('rd_hookB.elf', '/tmp/rd.elf')]:
    get(src, dst)
r = cw('chmod +x /tmp/wr.elf; sync; /tmp/wr.elf; echo RC=$?; echo __END_$(echo HB)', tok='HB', wait=300)
print('WRITE hookB:', r.decode('latin1', 'replace').replace('\r', '')[-150:], flush=True)
ok &= readback('hookB', 9701, 0x20000,
               open(os.path.join(HERE, 'rootfs_hook_crcneutral.bin'), 'rb').read(), 'HB')

# ---- header / CRC sanity (read-only) ----
for c in ['hexdump -C -s 0x326003C -n 4 /dev/mtd0',
          'hexdump -C -s 0x3260048 -n 4 /dev/mtd0',
          'hexdump -C -s 0x3240000 -n 16 /dev/mtd0',
          'hexdump -C -s 0x325FFF0 -n 16 /dev/mtd0']:
    print('===', c, '===', flush=True)
    print(cw(c, wait=60).decode('latin1', 'replace').replace('\r', '')[:400], flush=True)

cw('rm -f /tmp/kernB.bin /tmp/hookB.bin /tmp/wr.elf /tmp/rd.elf', wait=30)
t.close()
print('ALL_OK =', ok, flush=True)
