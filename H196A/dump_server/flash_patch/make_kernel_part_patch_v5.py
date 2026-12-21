#!/usr/bin/env python3
"""v5: v4 + patch the hardcoded partition count 9 -> 10 at 0x200AFC8.

The kernel's runtime fixup writes to the array at its original address, so
v2/v3 (which moved it) could never keep the correct bank-A values.  v4 keeps
the array at 0x436750, moves the two spi strings that sit right after it,
puts 'storage' at 0x436870 (entry 9), and extends the end pointer by one
entry.  All string references are redirected.
"""
import binascii
import struct
import zlib

BASE = r"Z:\VMShare\Router\H196A\\"
flash = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
k = bytearray(open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read())

LOAD = 0xC0008000
OLD_ARR = 0x436750          # kept in place
N = 9
NEW_ENTRY = OLD_ARR + N * 32  # 0x436870
NEW_END = NEW_ENTRY + 32      # 0x436890
STR1_OLD, STR2_OLD = 0x436870, 0x436880
STR1_NEW, STR2_NEW = 0x3FE770, 0x3FE790
NAME_OFF = 0x3FE7C0
NEW_OFF, NEW_SIZE = 0x03280000, 0x04D80000

ZIMG, GZ = 0x700020, 0x706608
ORIG_GZ_LEN = 0x2F9D1B
DATA_START, DATA_LEN = ZIMG + 0x40, 0x301C86
DATA_END = DATA_START + DATA_LEN
DTB = 0xA00360
C_ORIG = 0x2F886353
CRC_S, CRC_E = 0x700020, 0xA1FDEC
COMP = 0xA01CF0

# --- 1. relocate the two spi strings out of the way ---
s1 = bytes(k[STR1_OLD:STR1_OLD + 16])   # "spifc_read_fifo\0"
s2 = bytes(k[STR2_OLD:STR2_OLD + 18])   # "spifc_write_fifo\0"
assert s1 == b"spifc_read_fifo\x00", s1
assert s2.startswith(b"spifc_write_fifo\x00"), s2
assert all(x == 0 for x in k[STR1_NEW:STR1_NEW + len(s1)])
assert all(x == 0 for x in k[STR2_NEW:STR2_NEW + len(s2)])
k[STR1_NEW:STR1_NEW + len(s1)] = s1
k[STR2_NEW:STR2_NEW + len(s2)] = s2
assert all(x == 0 for x in k[NAME_OFF:NAME_OFF + 8])
k[NAME_OFF:NAME_OFF + 8] = b"storage\x00"

# --- 2. append the 10th partition entry in place ---
entry = (struct.pack("<I", LOAD + NAME_OFF) + b"\x00" * 4 +
         struct.pack("<QQ", NEW_SIZE, NEW_OFF) +
         struct.pack("<I", 0) + b"\x00" * 4)
assert len(entry) == 32
k[NEW_ENTRY:NEW_END] = entry

# --- 3. redirect references ---
# string refs used in printk
for a, old, new in [
    (0x200EE4, LOAD + STR1_OLD, LOAD + STR1_NEW),
    (0x201034, LOAD + STR2_OLD, LOAD + STR2_NEW),
    (0x45EB68, LOAD + STR2_OLD, LOAD + STR2_NEW),
]:
    assert struct.unpack_from("<I", k, a)[0] == old, (hex(a), hex(struct.unpack_from("<I", k, a)[0]))
    struct.pack_into("<I", k, a, new)
# array end pointer (was also the address of STR1_OLD)
assert struct.unpack_from("<I", k, 0x45EB64)[0] == LOAD + STR1_OLD
struct.pack_into("<I", k, 0x45EB64, LOAD + NEW_END)

# --- 3b. nr_parts is hardcoded to 9 in add_mtd_partitions() call ---
COUNT_OFF = 0x202FC8                  # virt 0xC020AFC8: mov r2, #9 (0xE3A02009)
assert struct.unpack_from("<I", k, COUNT_OFF)[0] == 0xE3A02009
struct.pack_into("<I", k, COUNT_OFF, 0xE3A0200A)   # mov r2, #10

# --- 4. recompress / CRCs / compensation ---
co = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
gz = co.compress(bytes(k)) + co.flush()
assert gz[:3] == b"\x1f\x8b\x08" and len(gz) <= ORIG_GZ_LEN
print("gzip orig %#x -> new %#x" % (ORIG_GZ_LEN, len(gz)))

full = bytearray(flash)
full[GZ:GZ + len(gz)] = gz
assert full[DTB:DTB + 4] == b"\xd0\x0d\xfe\xed"
assert full[GZ + len(gz):DATA_END] == flash[GZ + len(gz):DATA_END]
struct.pack_into(">I", full, ZIMG + 0x18,
                 binascii.crc32(bytes(full[DATA_START:DATA_END])) & 0xFFFFFFFF)
struct.pack_into(">I", full, ZIMG + 0x04, 0)
struct.pack_into(">I", full, ZIMG + 0x04,
                 binascii.crc32(bytes(full[ZIMG:ZIMG + 0x40])) & 0xFFFFFFFF)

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

# --- 5. verify ---
chk = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(bytes(full[GZ:]))
assert chk == bytes(k)
assert chk[STR1_NEW:STR1_NEW + len(s1)] == s1
assert chk[STR2_NEW:STR2_NEW + len(s2)] == s2
np = struct.unpack_from("<I", chk, NEW_ENTRY)[0]
nm = chk[np - LOAD:np - LOAD + 16].split(b"\x00")[0]
print("entry 9: name=%r size=%#x off=%#x" %
      (nm, struct.unpack_from("<Q", chk, NEW_ENTRY + 8)[0],
       struct.unpack_from("<Q", chk, NEW_ENTRY + 16)[0]))
assert nm == b"storage"
assert struct.unpack_from("<I", chk, 0x45EB64)[0] == LOAD + NEW_END
assert struct.unpack_from("<I", chk, COUNT_OFF)[0] == 0xE3A0200A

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
open(BASE + "dump_server\\kernel_with_storage_v5.bin", "wb").write(out)
mtd6 = out[0x700000:0xA20000]
open(BASE + "dump_server\\mtd6_new_v5.bin", "wb").write(mtd6)
print("OK: wrote kernel_with_storage_v5.bin and mtd6_new_v5.bin (%d bytes)" % len(mtd6))
