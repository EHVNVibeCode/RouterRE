#!/usr/bin/env python3
"""Restore the stray 0x4000000 block to FF and switch U-Boot env back to bank A.
Writes are limited to /dev/mtd0 @0x4000000 and @0xC0000. No reboot here."""
import re
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

HERE = r'Z:\VMShare\Router\H196A\dump_server'
t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


def parse_hexdump(text):
    hx = ''
    for line in text.replace('\r', '').splitlines():
        p = line.strip().split()
        if p and re.fullmatch(r'[0-9a-fA-F]{8}', p[0]):
            hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-fA-F]{2}', x))
    return bytes.fromhex(hx)


FILES = [
    ('ubenv_orig.bin', '/tmp/ubenv_orig.bin'),
    ('ff_block_4000000.bin', '/tmp/ff400.bin'),
    ('wr_fix_4000000.elf', '/tmp/wfix.elf'),
    ('wr_env_bankA.elf', '/tmp/wenv.elf'),
]
for src, dst in FILES:
    r = cw('wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, src))
    print('GET %-24s %s' % (src, r.decode('latin1', 'replace').replace('\r', '')[-90:]), flush=True)
print('LS:', cw('ls -l /tmp/ubenv_orig.bin /tmp/ff400.bin /tmp/wfix.elf /tmp/wenv.elf')
      .decode('latin1', 'replace').replace('\r', '')[-300:], flush=True)

# --- 1. fix 0x4000000 -> FF ---
r = cw('chmod +x /tmp/wfix.elf; sync; /tmp/wfix.elf; echo RC=$?; echo __END_$(echo Z1)', tok='Z1', wait=180)
txt = r.decode('latin1', 'replace').replace('\r', '')
print('WRITE 0x4000000:', txt[-300:], flush=True)

# --- 2. env -> bank A ---
r = cw('chmod +x /tmp/wenv.elf; sync; /tmp/wenv.elf; echo RC=$?; echo __END_$(echo Z2)', tok='Z2', wait=180)
txt = r.decode('latin1', 'replace').replace('\r', '')
print('WRITE 0xC0000:', txt[-300:], flush=True)

# --- verify ---
print('=== verify 0x4000000 first/mid/last ===', flush=True)
for off in [0x4000000, 0x4001000, 0x4001FF0]:
    r = cw('hexdump -C -s %d -n 16 /dev/mtd0' % off)
    print('%#x:' % off, parse_hexdump(r.decode('latin1', 'replace')).hex(' '), flush=True)

print('=== verify env ===', flush=True)
r = cw('hexdump -C -s 0xC0000 -n 4096 /dev/mtd0', wait=180)
live_env = parse_hexdump(r.decode('latin1', 'replace'))
orig_env = open(HERE + r'\ubenv_orig.bin', 'rb').read()
print('env bytes read=%d, equals stock=%s' % (len(live_env), live_env == orig_env), flush=True)
if len(live_env) >= 4096:
    i = live_env.find(b'versioninfo=')
    print('live versioninfo:', live_env[i:live_env.find(b'\x00', i)], flush=True)
t.close()
