#!/usr/bin/env python3
"""v3: add a real 'storage' MTD partition to bank A kernel.

v2 moved the partition array to free RAM but left the *template* values of
entries 6-8 (mtd6/mtd7 = 0x1900000, mtd8 = rest of flash).  The kernel's
runtime fixup writes to the ORIGINAL array, so a relocated array never gets
fixed up.  v3 pre-applies the observed stock-bank-A values to entries 6-8
before appending the new entry.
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
NEW_END = NEW_ARR + (N + 1) * 32          # 10 entries
NAME_OFF = FREE + 0x150
NEW_OFF, NEW_SIZE = 0x03280000, 0x04D80000

ZIMG = 0x700020
GZ = 0x706608
ORIG_GZ_LEN = 0x2F9D1B
DATA_START, DATA_LEN = ZIMG + 0x40, 0x301C86
DATA_END = DATA_START + DATA_LEN          # 0xA01CE6
DTB = 0xA00360
C_ORIG = 0x2F886353
CRC_S, CRC_E = 0x700020, 0xA1FDEC
COMP = 0xA01CF0

# --- copy the whole stock array (9 entries) ---
k[NEW_ARR:NEW_ARR + N * 32] = k[OLD_ARR:OLD_ARR + N * 32]
assert k[NAME_OFF:NAME_OFF + 8] == b'\x00' * 8
k[NAME_OFF:NAME_OFF + 8] = b"storage\x00"

# --- pre-apply the fixup that the kernel normally does at boot (bank A) ---
# entry layout: name ptr(+0), pad(+4), size u64(+8), offset u64(+16),
#               flags(+24), of_node(+28)
for idx, size, offset in [
    (6, 0x320000, 0x700000),      # kernel1
    (7, 0x320000, 0x2000000),     # kernel2
    (8, 0xF40000, 0xA20000),      # rootfs (bank A)
]:
    e = NEW_ARR + idx * 32
    struct.pack_into("<Q", k, e + 8, size)
    struct.pack_into("<Q", k, e + 16, offset)

entry = (struct.pack("<I", LOAD + NAME_OFF) + b"\x00" * 4 +
         struct.pack("<QQ", NEW_SIZE, NEW_OFF) +
         struct.pack("<I", 0) + b"\x00" * 4)
assert len(entry) == 32
k[NEW_ARR + N * 32:NEW_END] = entry

# --- redirect the array pointers (same sites as v2) ---
for a, val in [(0x200C4C, LOAD + NEW_ARR),
               (0x45EB60, LOAD + NEW_ARR),
               (0x45EB64, LOAD + NEW_END)]:
    struct.pack_into("<I", k, a, val)

# --- recompress ---
co = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
gz = co.compress(bytes(k)) + co.flush()
assert gz[:3] == b"\x1f\x8b\x08"
assert len(gz) <= ORIG_GZ_LEN
print("gzip orig %#x -> new %#x" % (ORIG_GZ_LEN, len(gz)))

# --- write only the gzip stream into the original flash copy ---
full = bytearray(flash)
full[GZ:GZ + len(gz)] = gz
assert full[DTB:DTB + 4] == b"\xd0\x0d\xfe\xed"
assert full[GZ + len(gz):DATA_END] == flash[GZ + len(gz):DATA_END]

# --- uImage CRCs ---
struct.pack_into(">I", full, ZIMG + 0x18,
                 binascii.crc32(bytes(full[DATA_START:DATA_END])) & 0xFFFFFFFF)
struct.pack_into(">I", full, ZIMG + 0x04, 0)
struct.pack_into(">I", full, ZIMG + 0x04,
                 binascii.crc32(bytes(full[ZIMG:ZIMG + 0x40])) & 0xFFFFFFFF)

# --- make version-header kernel CRC stay 0x2F886353 ---
assert struct.unpack_from("<I", flash, 0x196003C)[0] == C_ORIG
assert all(x == 0 for x in full[COMP:COMP + 4])
suffix = bytes(full[COMP + 4:CRC_E])
prefix_crc = zlib.crc32(bytes(full[CRC_S:COMP]))

def F(x):
    return zlib.crc32(suffix, zlib.crc32(x, prefix_crc))

F0 = F(b"\x00" * 4)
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

# --- verify ---
chk = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(bytes(full[GZ:]))
assert chk == bytes(k)
assert full[DTB:DTB + 4] == b"\xd0\x0d\xfe\xed"
for idx in (6, 7, 8, 9):
    e = NEW_ARR + idx * 32
    nm = chk[struct.unpack_from("<I", chk, e)[0] - LOAD:
             struct.unpack_from("<I", chk, e)[0] - LOAD + 16].split(b"\x00")[0]
    print("  [%d] %-10r size=%#x off=%#x" %
          (idx, nm, struct.unpack_from("<Q", chk, e + 8)[0],
           struct.unpack_from("<Q", chk, e + 16)[0]))
assert struct.unpack_from("<I", chk, 0x200C4C)[0] == LOAD + NEW_ARR
assert struct.unpack_from("<I", chk, 0x45EB60)[0] == LOAD + NEW_ARR
assert struct.unpack_from("<I", chk, 0x45EB64)[0] == LOAD + NEW_END

diffs = [i for i in range(len(flash)) if flash[i] != full[i]]
d = zlib.decompressobj(16 + zlib.MAX_WBITS)
d.decompress(full[GZ:])
consumed = len(full) - GZ - len(d.unused_data)
allowed = set(range(GZ, GZ + consumed)) | {ZIMG + 4, ZIMG + 5, ZIMG + 6, ZIMG + 7,
            ZIMG + 0x18, ZIMG + 0x19, ZIMG + 0x1A, ZIMG + 0x1B,
            COMP, COMP + 1, COMP + 2, COMP + 3}
stray = [i for i in diffs if i not in allowed]
print("changed=%d stray=%d %s" % (len(diffs), len(stray), [hex(x) for x in stray[:8]]))
assert not stray

out = bytes(full)
open(BASE + "dump_server\\kernel_with_storage_v3.bin", "wb").write(out)
mtd6 = out[0x700000:0xA20000]
open(BASE + "dump_server\\mtd6_new_v3.bin", "wb").write(mtd6)
print("OK: wrote kernel_with_storage_v3.bin and mtd6_new_v3.bin (%d bytes)" % len(mtd6))
