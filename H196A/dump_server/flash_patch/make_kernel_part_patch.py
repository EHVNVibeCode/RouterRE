#!/usr/bin/env python3
"""Patch kernel zImage: add a 10th mtd partition 'storage' over free flash."""
import binascii
import struct
import zlib

BASE = r"Z:\VMShare\Router\H196A\\"
flash = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
k = bytearray(open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read())
LOAD = 0xC0008000
OLD_ARR, N = 0x436750, 9
FREE = 0x3FE770                      # 0x3FE-byte zero run, 16-byte aligned
NEW_ARR = FREE
NEW_END = NEW_ARR + (N + 1) * 32
NAME_OFF = FREE + 0x150
NEW_OFF, NEW_SIZE = 0x03280000, 0x04D80000

print("free region zero?", all(x == 0 for x in k[FREE:NEW_END + 0x20]),
      "need", NEW_END + 0x20 - FREE)

# 1. copy 9 existing entries, append new one
k[NEW_ARR:NEW_ARR + N * 32] = k[OLD_ARR:OLD_ARR + N * 32]
k[NAME_OFF:NAME_OFF + 8] = b"storage\x00"
entry = (struct.pack("<I", LOAD + NAME_OFF) + b"\x00" * 4 +
         struct.pack("<QQ", NEW_SIZE, NEW_OFF) +
         struct.pack("<I", 0) + b"\x00" * 4)
assert len(entry) == 32
k[NEW_ARR + N * 32:NEW_END] = entry

# 2. redirect both references to the array
struct.pack_into("<I", k, 0x200C4C, LOAD + NEW_ARR)   # getter literal
struct.pack_into("<I", k, 0x45EB60, LOAD + NEW_ARR)   # (start,end) table
struct.pack_into("<I", k, 0x45EB64, LOAD + NEW_END)

# 3. recompress
co = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
gz = co.compress(bytes(k)) + co.flush()
print("new gzip len", hex(len(gz)))

# 4. rebuild image: prefix 0x65E8 (uImage header + decompressor) + gz + pad
ZIMG = 0x700020
ORIG_TOTAL = 0x40 + 0x301C86          # header + data
prefix = flash[ZIMG:ZIMG + 0x65E8]
assert gz[0:3] == b"\x1f\x8b\x08"
img = bytearray(prefix + gz)
pad = ORIG_TOTAL - len(img)
assert pad >= 0, "compressed too big by %d" % -pad
img += b"\x00" * pad
assert len(img) == ORIG_TOTAL
print("padding", hex(pad))

# 5. verify round-trip decompress (gzip at img offset 0x65E8)
dec = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(bytes(img[0x65E8:]))
assert dec == bytes(k), "decompress mismatch"
print("roundtrip OK")

# 6. update uImage CRCs: dcrc @+0x18 covers data; hcrc @+0x04 covers header w/ hcrc=0
struct.pack_into(">I", img, 0x18, binascii.crc32(bytes(img[0x40:])) & 0xFFFFFFFF)
struct.pack_into(">I", img, 0x04, 0)
struct.pack_into(">I", img, 0x04, binascii.crc32(bytes(img[0:0x40])) & 0xFFFFFFFF)
print("new hcrc %08x dcrc %08x" % (struct.unpack_from(">I", img, 4)[0],
                                   struct.unpack_from(">I", img, 0x18)[0]))

# 7. CRC-neutral: adjust 4 bytes AFTER the uImage (inside CRC region, unused by
#    bootm/gunzip) so version-header CRC stays. Header CRCs already final.
full = bytearray(flash)
full[ZIMG:ZIMG + len(img)] = img
C_ORIG = 0x2F886353
crc_start, crc_end = 0x700020, 0xA1FDEC
assert struct.unpack_from("<I", flash, 0x196003C)[0] == C_ORIG
p = 0xA01CF0                         # zero padding after uImage data
assert crc_start < p and p + 4 < crc_end
assert all(x == 0 for x in full[p:p + 4])
suffix = bytes(full[p + 4:crc_end])
prefix_crc = zlib.crc32(bytes(full[crc_start:p]))

def F(x):
    return zlib.crc32(suffix, zlib.crc32(x, prefix_crc))

F0 = F(b"\x00\x00\x00\x00")
target = C_ORIG ^ F0
M = []
for j in range(32):
    col = F((1 << j).to_bytes(4, "little")) ^ F0
    M.append([(col >> i) & 1 for i in range(32)])
A = [[M[j][i] for j in range(32)] for i in range(32)]
b = [(target >> i) & 1 for i in range(32)]
for col in range(32):
    pr = next((r for r in range(col, 32) if A[r][col]), None)
    if pr is None: continue
    A[col], A[pr] = A[pr], A[col]; b[col], b[pr] = b[pr], b[col]
    for r in range(32):
        if r != col and A[r][col]:
            A[r] = [u ^ v for u, v in zip(A[r], A[col])]; b[r] ^= b[col]
X = sum((1 << i) for i in range(32) if b[i]).to_bytes(4, "little")
full[p:p + 4] = X
final_crc = zlib.crc32(full[crc_start:crc_end]) & 0xFFFFFFFF
print("compensation @flash %#x = %s ; final kernel CRC %08x match=%s"
      % (p, X.hex(), final_crc, final_crc == C_ORIG))
assert final_crc == C_ORIG

# 8. verify new array in decompressed image (after CRC-neutral edit)
chk = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(
    bytes(full[ZIMG + 0x65E8:ZIMG + 0x65E8 + len(gz)]))
np = struct.unpack_from("<I", chk, NEW_ARR + 9 * 32)[0]
nsz, noff = struct.unpack_from("<QQ", chk, NEW_ARR + 9 * 32 + 8)
print("new entry name ptr %#x size %#x off %#x" % (np, nsz, noff))
assert nsz == NEW_SIZE and noff == NEW_OFF
assert struct.unpack_from("<I", chk, 0x200C4C)[0] == LOAD + NEW_ARR
# header CRCs must still match after compensation (comp is outside image)
_final = full[ZIMG:ZIMG + len(img)]
assert struct.unpack_from(">I", _final, 0x18)[0] == zlib.crc32(bytes(_final[0x40:])) & 0xFFFFFFFF
_hd = bytearray(_final[0:0x40]); struct.pack_into(">I", _hd, 4, 0)
assert struct.unpack_from(">I", _final, 4)[0] == zlib.crc32(bytes(_hd)) & 0xFFFFFFFF
print("final uImage CRCs OK")

out = bytes(full)
open(BASE + "dump_server\\kernel_with_storage.bin", "wb").write(out)
mtd6 = out[0x700000:0xA20000]
assert len(mtd6) == 0x320000
open(BASE + "dump_server\\mtd6_new.bin", "wb").write(mtd6)
print("wrote kernel_with_storage.bin and mtd6_new.bin (%d bytes)" % len(mtd6))
