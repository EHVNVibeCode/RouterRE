#!/usr/bin/env python3
"""Build a rootfs patch that keeps CRC32(rootfs) == 0xE65463EC (CRC-neutral)."""
import zlib
from Crypto.Cipher import AES

BASE = r"Z:\VMShare\Router\H196A\\"
KEY = b"H196Af9ce4ff764f"
RF_START, RF_LEN = 0xA20000, 0xF40000
RF_END = RF_START + RF_LEN
BLK_OFF, BLK_LEN = 0xF20000, 0x20000
C_ORIG = 0xE65463EC

orig_flash = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
orig_rf = orig_flash[RF_START:RF_END]
assert zlib.crc32(orig_rf) & 0xFFFFFFFF == C_ORIG

patched_dec = open(BASE + "H196A_live_mtd8_inittab_patched.bin", "rb").read()
assert len(patched_dec) == RF_LEN

new_rf = bytearray(orig_rf)
cipher = AES.new(KEY, AES.MODE_ECB)
new_rf[BLK_OFF:BLK_OFF + BLK_LEN] = cipher.encrypt(patched_dec[BLK_OFF:BLK_OFF + BLK_LEN])
print("patched rootfs CRC = %08x (want %08x)" % (zlib.crc32(new_rf) & 0xFFFFFFFF, C_ORIG))

# find all-FF plaintext blocks (ciphertext == AES(FF*16)) inside patched block
ff_cipher = cipher.encrypt(b"\xff" * 16)
cands = [off for off in range(BLK_OFF, BLK_OFF + BLK_LEN - 15, 16)
         if new_rf[off:off + 16] == ff_cipher]
print("free-space 16B blocks:", len(cands),
      "first", [hex(x) for x in cands[:2]], "last", [hex(x) for x in cands[-2:]])
if not cands:
    raise SystemExit("no free-space block found")

p = cands[-1]  # deepest free block -> after all JFFS2 nodes
prefix = zlib.crc32(bytes(new_rf[:p]))
suffix = bytes(new_rf[p + 4:])

def F(x4):
    return zlib.crc32(suffix, zlib.crc32(x4, prefix) & 0xFFFFFFFF) & 0xFFFFFFFF

F0 = F(b"\x00\x00\x00\x00")
target = C_ORIG ^ F0

# L(x) = F(x) ^ F0 is linear over the 32 bits of x. Solve L(x) = target.
M = []
for j in range(32):
    col = F((1 << j).to_bytes(4, "little")) ^ F0
    M.append([(col >> i) & 1 for i in range(32)])
A = [[M[j][i] for j in range(32)] for i in range(32)]
b = [(target >> i) & 1 for i in range(32)]
for col in range(32):
    pr = next((r for r in range(col, 32) if A[r][col]), None)
    if pr is None:
        continue
    A[col], A[pr] = A[pr], A[col]
    b[col], b[pr] = b[pr], b[col]
    for r in range(32):
        if r != col and A[r][col]:
            A[r] = [u ^ v for u, v in zip(A[r], A[col])]
            b[r] ^= b[col]
xint = sum((1 << i) for i in range(32) if b[i])
X = xint.to_bytes(4, "little")
print("compensation @ rootfs %#x (flash %#x) bytes = %s" % (p, RF_START + p, X.hex()))

new_rf[p:p + 4] = X
final = zlib.crc32(new_rf) & 0xFFFFFFFF
print("FINAL rootfs CRC = %08x match=%s" % (final, final == C_ORIG))
assert final == C_ORIG

out = bytes(new_rf[BLK_OFF:BLK_OFF + BLK_LEN])
open(BASE + "dump_server\\rootfs_hook_crcneutral.bin", "wb").write(out)
print("wrote rootfs_hook_crcneutral.bin (%d bytes)" % len(out))
