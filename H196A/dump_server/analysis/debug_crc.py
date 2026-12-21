#!/usr/bin/env python3
import zlib
from Crypto.Cipher import AES
BASE = r"Z:\VMShare\Router\H196A\\"
KEY = b"H196Af9ce4ff764f"
RF_START, RF_LEN, BLK_OFF, BLK_LEN = 0xA20000, 0xF40000, 0xF20000, 0x20000
orig = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()[RF_START:RF_START + RF_LEN]
dec = open(BASE + "H196A_live_mtd8_inittab_patched.bin", "rb").read()
rf = bytearray(orig)
rf[BLK_OFF:BLK_OFF + BLK_LEN] = AES.new(KEY, AES.MODE_ECB).encrypt(dec[BLK_OFF:BLK_OFF + BLK_LEN])
p = 0xF3FFF0
prefix = zlib.crc32(bytes(rf[:p]))
suffix = bytes(rf[p + 4:])

def F(x4):
    return zlib.crc32(suffix, zlib.crc32(x4, prefix))

# test F equals real crc32 of whole message
whole = bytes(rf)
for x in [b"\x00\x00\x00\x00", b"\x4e\x4d\x8e\x38"]:
    test = whole[:p] + x + whole[p + 4:]
    print("F", x.hex(), hex(F(x)), "real", hex(zlib.crc32(test)))

F0 = F(b"\x00\x00\x00\x00")
a = b"\x12\x34\x56\x78"; b = b"\xaa\xbb\xcc\xdd"
print("lin a^b:", hex(F(bytes(u ^ v for u, v in zip(a, b))) ^ F0),
      "Fa^Fb:", hex((F(a) ^ F0) ^ (F(b) ^ F0)))

# build matrix and solve
target = 0xE65463EC ^ F0
M = []
for j in range(32):
    col = F((1 << j).to_bytes(4, "little")) ^ F0
    M.append([(col >> i) & 1 for i in range(32)])
A = [[M[j][i] for j in range(32)] for i in range(32)]
bb = [(target >> i) & 1 for i in range(32)]
for col in range(32):
    pr = next((r for r in range(col, 32) if A[r][col]), None)
    if pr is None:
        continue
    A[col], A[pr] = A[pr], A[col]
    bb[col], bb[pr] = bb[pr], bb[col]
    for r in range(32):
        if r != col and A[r][col]:
            A[r] = [u ^ v for u, v in zip(A[r], A[col])]
            bb[r] ^= bb[col]
xint = sum((1 << i) for i in range(32) if bb[i])
X = xint.to_bytes(4, "little")
print("X", X.hex(), "F(X)", hex(F(X)), "want", hex(0xE65463EC))
