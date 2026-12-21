#!/usr/bin/env python3
import sys
from Crypto.Cipher import AES

P = bytes.fromhex('851901e02b000000e66e267d01000000')
C = bytes.fromhex('3eb618431c71df021e0c8796c7accf33')
path = sys.argv[1]
d = open(path, 'rb').read()
print('scan', path, len(d))
base = 0x40400000
c16 = AES.new  # alias
found = 0
for i in range(0, len(d) - 16):
    k = d[i:i+16]
    if AES.new(k, AES.MODE_ECB).encrypt(P) == C:
        print('*** MATCH AES-128 key @ phys %#x = %s %r' % (base + i, k.hex(), k))
        found += 1
    if i + 32 <= len(d):
        k2 = d[i:i+32]
        if AES.new(k2, AES.MODE_ECB).encrypt(P) == C:
            print('*** MATCH AES-256 key @ phys %#x = %s %r' % (base + i, k2.hex(), k2))
            found += 1
print('done, hits', found)
