#!/usr/bin/env python3
"""Rebuild done; upload corrected writer and restore block 0x4000000 to FF."""
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')

def cw(cmd, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)

def ph(txt):
    hx = ''
    for line in txt.replace('\r', '').splitlines():
        p = line.strip().split()
        if p and re.fullmatch(r'[0-9a-fA-F]{8}', p[0]):
            hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-fA-F]{2}', x))
    return bytes.fromhex(hx)

print('GET:', cw('wget -O /tmp/wfix.elf http://192.168.33.2:8000/wr_fix_4000000.elf 2>&1')
      .decode('latin1', 'replace').replace('\r', '')[-100:], flush=True)
r = cw('chmod +x /tmp/wfix.elf; sync; /tmp/wfix.elf; echo RC=$?; echo __END_$(echo F1)', tok='F1', wait=180)
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-250:], flush=True)

for off in [0x4000000, 0x4001000, 0x4001FF0]:
    print('%#x:' % off, ph(cw('hexdump -C -s %d -n 16 /dev/mtd0' % off)
                            .decode('latin1', 'replace')).hex(' '), flush=True)

print('=== env versioninfo (after write) ===', flush=True)
r = cw('hexdump -C -s 0xC0200 -n 80 /dev/mtd0')
print(ph(r.decode('latin1', 'replace')).decode('latin1', 'replace'), flush=True)
t.close()
