#!/usr/bin/env python3
from Crypto.Cipher import AES

raw = bytes.fromhex('7b1fe71f776fb0fca8224e6de5180a7c')
expect = bytes.fromhex('851902e0ba000000899a4efed4010000')
d = open(r"Z:\VMShare\Router\H196A\dump_server\ramkey_now.bin", "rb").read()
old = b'H196Af9ce4ff764f'
print('old key decrypt', AES.new(old, AES.MODE_ECB).decrypt(raw).hex())
print('old key in ram?', d.find(old))
found = 0
for i in range(0, len(d) - 16):
    k = d[i:i + 16]
    if AES.new(k, AES.MODE_ECB).decrypt(raw) == expect:
        print('*** KEY FOUND @%+d = %s %r' % (i, k.hex(), k))
        found += 1
print('hits', found)
