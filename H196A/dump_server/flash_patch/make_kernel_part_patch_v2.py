#!/usr/bin/env python3
"""v2: patch zImage partition table WITHOUT destroying the appended DTB.

v1 bug: rebuilt image = prefix + new_gz + zero_pad, which wiped the DTB at
0xA00360 (and all strings up to 0xA01CE6) -> kernel dies -> boot loop.

v2 fix: start from the original flash and overwrite ONLY the gzip stream.
The new stream is shorter by 0x478, so the old tail + DTB stay untouched
(gunzip stops at its own trailer, trailing bytes are ignored).
"""
import binascii
import struct
import zlib

BASE = r"Z:\VMShare\Router\H196A\\"
flash = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
k = bytearray(open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read())

LOAD = 0xC0008000
OLD_ARR, N = 0x436750, 9
FREE = 0x3FE770
NEW_ARR = FREE
NEW_END = NEW_ARR + (N + 1) * 32
NAME_OFF = FREE + 0x150
NEW_OFF, NEW_SIZE = 0x03280000, 0x04D80000

ZIMG = 0x700020
GZ = 0x706608
ORIG_GZ_LEN = 0x2F9D1B
DATA_START = ZIMG + 0x40
DATA_LEN = 0x301C86
DATA_END = DATA_START + DATA_LEN       # 0xA01CE6
DTB = 0xA00360
C_ORIG = 0x2F886353
CRC_S, CRC_E = 0x700020, 0xA1FDEC
COMP = 0xA01CF0

# --- 1. partition-table patch in the decompressed kernel (same as v1) ---
k[NEW_ARR:NEW_ARR + N * 32] = k[OLD_ARR:OLD_ARR + N * 32]
k[NAME_OFF:NAME_OFF + 8] = b"storage\x00"
entry = (struct.pack("<I", LOAD + NAME_OFF) + b"\x00" * 4 +
         struct.pack("<QQ", NEW_SIZE, NEW_OFF) +
         struct.pack("<I", 0) + b"\x00" * 4)
assert len(entry) == 32
k[NEW_ARR + N * 32:NEW_END] = entry
struct.pack_into("<I", k, 0x200C4C, LOAD + NEW_ARR)
struct.pack_into("<I", k, 0x45EB60, LOAD + NEW_ARR)
struct.pack_into("<I", k, 0x45EB64, LOAD + NEW_END)

# --- 2. recompress ---
co = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
gz = co.compress(bytes(k)) + co.flush()
assert gz[:3] == b"\x1f\x8b\x08"
assert len(gz) <= ORIG_GZ_LEN, "new gzip is larger than original"
print("gzip: orig %#x -> new %#x (shorter by %#x)" % (ORIG_GZ_LEN, len(gz), ORIG_GZ_LEN - len(gz)))

# --- 3. overwrite ONLY the gzip stream in a copy of the original flash ---
full = bytearray(flash)
full[GZ:GZ + len(gz)] = gz
# everything after the new stream (old gzip tail, DTB, strings, padding) is intact
assert full[DTB:DTB + 4] == b"\xd0\x0d\xfe\xed", "DTB must survive"

# --- 4. uImage CRCs ---
struct.pack_into(">I", full, ZIMG + 0x18,
                 binascii.crc32(bytes(full[DATA_START:DATA_END])) & 0xFFFFFFFF)
struct.pack_into(">I", full, ZIMG + 0x04, 0)
struct.pack_into(">I", full, ZIMG + 0x04,
                 binascii.crc32(bytes(full[ZIMG:ZIMG + 0x40])) & 0xFFFFFFFF)
print("hcrc %08x dcrc %08x" % (struct.unpack_from(">I", full, ZIMG + 4)[0],
                               struct.unpack_from(">I", full, ZIMG + 0x18)[0]))

# --- 5. CRC-neutral at COMP so version-header +0x3C stays 0x2F886353 ---
assert struct.unpack_from("<I", flash, 0x196003C)[0] == C_ORIG
assert all(x == 0 for x in full[COMP:COMP + 4])
suffix = bytes(full[COMP + 4:CRC_E])
prefix_crc = zlib.crc32(bytes(full[CRC_S:COMP]))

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
    if pr is None:
        continue
    A[col], A[pr] = A[pr], A[col]
    b[col], b[pr] = b[pr], b[col]
    for r in range(32):
        if r != col and A[r][col]:
            A[r] = [u ^ v for u, v in zip(A[r], A[col])]
            b[r] ^= b[col]
X = sum((1 << i) for i in range(32) if b[i]).to_bytes(4, "little")
full[COMP:COMP + 4] = X
final_crc = zlib.crc32(bytes(full[CRC_S:CRC_E])) & 0xFFFFFFFF
print("comp @%#x = %s ; kernel CRC %08x match=%s" % (COMP, X.hex(), final_crc, final_crc == C_ORIG))
assert final_crc == C_ORIG

# --- 6. verify everything ---
chk = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(bytes(full[GZ:GZ + len(gz)]))
assert chk == bytes(k), "decompress roundtrip mismatch"
assert struct.unpack_from("<I", chk, 0x200C4C)[0] == LOAD + NEW_ARR
nsz, noff = struct.unpack_from("<QQ", chk, NEW_ARR + 9 * 32 + 8)
assert (nsz, noff) == (NEW_SIZE, NEW_OFF)
assert full[DTB:DTB + 4] == b"\xd0\x0d\xfe\xed"
assert struct.unpack_from(">I", full, ZIMG + 0x18)[0] == \
       binascii.crc32(bytes(full[DATA_START:DATA_END])) & 0xFFFFFFFF
_hd = bytearray(full[ZIMG:ZIMG + 0x40]); struct.pack_into(">I", _hd, 4, 0)
assert struct.unpack_from(">I", full, ZIMG + 4)[0] == binascii.crc32(bytes(_hd)) & 0xFFFFFFFF

# confirm no byte outside gzip stream + CRCs + comp changed
diffs = [i for i in range(len(flash)) if flash[i] != full[i]]
allowed = set(range(GZ, GZ + len(gz))) | {ZIMG + 4, ZIMG + 5, ZIMG + 6, ZIMG + 7,
            ZIMG + 0x18, ZIMG + 0x19, ZIMG + 0x1A, ZIMG + 0x1B,
            COMP, COMP + 1, COMP + 2, COMP + 3}
stray = [i for i in diffs if i not in allowed]
print("changed bytes: %d ; stray: %d %s" % (len(diffs), len(stray), [hex(x) for x in stray[:10]]))
assert not stray

out = bytes(full)
open(BASE + "dump_server\\kernel_with_storage_v2.bin", "wb").write(out)
mtd6 = out[0x700000:0xA20000]
open(BASE + "dump_server\\mtd6_new_v2.bin", "wb").write(mtd6)
print("OK: wrote kernel_with_storage_v2.bin and mtd6_new_v2.bin (%d bytes mtd6)" % len(mtd6))
