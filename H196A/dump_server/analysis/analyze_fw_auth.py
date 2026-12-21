#!/usr/bin/env python3
import hashlib
import struct
import zlib
from Crypto.Cipher import AES

d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
key = b'H196Af9ce4ff764f'
A = bytes.fromhex('000070000500000001000000aba2e0ae')
B = bytes.fromhex('000000020500000001000000b50f5f76')
print('AES dec A', AES.new(key, AES.MODE_ECB).decrypt(A).hex(' '))
print('AES dec B', AES.new(key, AES.MODE_ECB).decrypt(B).hex(' '))

for name, s, e in [('A', 0x700000, 0x1960000), ('B', 0x2000000, 0x3260000)]:
    data = d[s:e]
    print(name, 'sha256 first4', hashlib.sha256(data).digest()[:4].hex(),
          'md5 first4', hashlib.md5(data).digest()[:4].hex())

# try CRC over headered region / firmware excluding version header etc
for name, s, e in [('A_no_hdr', 0x700000, 0x1960000),
                   ('A_kernel', 0x700000, 0xA20000),
                   ('A_rootfs', 0xA20000, 0x1960000),
                   ('A_hdr', 0x1960000, 0x1961000)]:
    data = d[s:e]
    print(name, hex(zlib.crc32(data) & 0xffffffff))
