#!/usr/bin/env python3
import re
import sys
from Crypto.Cipher import AES
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run


def parse(r):
    s = r.decode('latin1', 'replace').replace('\r', '')
    hx = ''
    for line in s.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and re.fullmatch(r'[0-9a-f]{8}', parts[0]):
            hx += ''.join(p for p in parts[1:] if re.fullmatch(r'[0-9a-f]{2}', p))
    return bytes.fromhex(hx)


t = login('192.168.33.1', 'admin', '<password>')
key = b'H196Af9ce4ff764f'
for label, off in [('bankA node', 0x19468F0), ('bankB node', 0x32468F0)]:
    r = run(t, 'hexdump -C -s %d -n 64 /dev/mtd0' % off)
    raw = parse(r)
    dec = AES.new(key, AES.MODE_ECB).decrypt(raw[:48]) if len(raw) >= 48 else b''
    print(label, 'raw', raw[:16].hex(' '))
    print('  dec', dec.hex(' '), ''.join(chr(c) if 32 <= c < 127 else '.' for c in dec))
t.close()
