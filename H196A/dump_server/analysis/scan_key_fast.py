#!/usr/bin/env python3
import sys
from Crypto.Cipher import AES

P = bytes.fromhex('851901e02b000000e66e267d01000000')
C = bytes.fromhex('3eb618431c71df021e0c8796c7accf33')
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
limit = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x800000
print("scanning 0..%#x" % limit)
for i in range(0, min(limit, len(d)) - 16):
    if AES.new(d[i:i+16], AES.MODE_ECB).encrypt(P) == C:
        print("*** MATCH AES-128 key @%#x = %s %r" % (i, d[i:i+16].hex(), d[i:i+16]))
        break
else:
    print("no match")
