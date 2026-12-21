#!/usr/bin/env python3
"""Read-only verification of the v2 kernel image before touching the old router."""
import binascii
import struct
import zlib

BASE = r"Z:\VMShare\Router\H196A\\"
DS = BASE + "dump_server\\"
orig = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
v1 = open(DS + "kernel_with_storage.bin", "rb").read()
v2 = open(DS + "kernel_with_storage_v2.bin", "rb").read()

ZIMG, GZ = 0x700020, 0x706608
ORIG_GZ_LEN = 0x2F9D1B
GZ_END = GZ + ORIG_GZ_LEN          # 0xA00323
DATA_START, DATA_LEN = ZIMG + 0x40, 0x301C86
DATA_END = DATA_START + DATA_LEN   # 0xA01CE6
DTB = 0xA00360
C_ORIG = 0x2F886353
COMP, CRC_E = 0xA01CF0, 0xA1FDEC

print("== 1. v1 (the one that bricked it) ==")
print("   DTB magic orig=%s v1=%s" % (orig[DTB:DTB+4].hex(), v1[DTB:DTB+4].hex()))
z1 = [i for i in range(GZ_END, DATA_END) if orig[i] != 0]
z1n = [i for i in z1 if v1[i] == 0]
print("   non-zero bytes in orig tail: %d ; of those ZEROED by v1: %d" % (len(z1), len(z1n)))
print("   first zeroed: %s" % [hex(x) for x in z1n[:8]])

print("== 2. v2 (ready to flash) ==")
print("   size=%#x" % len(v2))
print("   DTB magic @%#x = %s (orig %s) identical=%s"
      % (DTB, v2[DTB:DTB+4].hex(), orig[DTB:DTB+4].hex(), v2[DTB:DTB+4] == orig[DTB:DTB+4]))
print("   DTB region %#x..%#x byte-identical to stock=%s"
      % (GZ_END, DATA_END, v2[GZ_END:DATA_END] == orig[GZ_END:DATA_END]))
print("   comp @%#x = %s (orig %s)" % (COMP, v2[COMP:COMP+4].hex(), orig[COMP:COMP+4].hex()))
crc = zlib.crc32(v2[0x700020:CRC_E]) & 0xFFFFFFFF
print("   version hdr CRC @0x196003C = %08x (want %08x) match=%s"
      % (struct.unpack_from("<I", v2, 0x196003C)[0], C_ORIG,
         struct.unpack_from("<I", v2, 0x196003C)[0] == C_ORIG))
print("   computed CRC over 0x700020..0xA1FDEC = %08x match=%s" % (crc, crc == C_ORIG))
dcrc = struct.unpack_from(">I", v2, ZIMG + 0x18)[0]
actual = binascii.crc32(v2[DATA_START:DATA_END]) & 0xFFFFFFFF
print("   uImage dcrc stored=%08x actual=%08x match=%s" % (dcrc, actual, dcrc == actual))
h = bytearray(v2[ZIMG:ZIMG+0x40]); struct.pack_into(">I", h, 4, 0)
hcrc = struct.unpack_from(">I", v2, ZIMG + 4)[0]
print("   uImage hcrc stored=%08x actual=%08x match=%s"
      % (hcrc, binascii.crc32(h) & 0xFFFFFFFF, hcrc == (binascii.crc32(h) & 0xFFFFFFFF)))

# gzip roundtrip + new partition entry
g = zlib.decompressobj(16 + zlib.MAX_WBITS)
k = g.decompress(v2[GZ:])
print("   decompressed size=%#x (stock %#x)" % (len(k), len(open(DS+"kernel_decompressed.bin","rb").read())))
LOAD = 0xC0008000
arr = 0x3FE770
nsz, noff = struct.unpack_from("<QQ", k, arr + 9*32 + 8)
print("   new 'storage' entry: offset=%#x size=%#x name=%r" % (noff, nsz, k[arr+0x150:arr+0x158]))
print("   refs: 0x200C4C=%#x 0x45EB60=%#x 0x45EB64=%#x"
      % (struct.unpack_from("<I", k, 0x200C4C)[0], struct.unpack_from("<I", k, 0x45EB60)[0],
         struct.unpack_from("<I", k, 0x45EB64)[0]))

# only allowed bytes changed
diffs = [i for i in range(len(orig)) if orig[i] != v2[i]]
allowed = set(range(GZ, GZ + len(v2[GZ:GZ+ORIG_GZ_LEN]))) | {ZIMG+4, ZIMG+5, ZIMG+6, ZIMG+7,
            ZIMG+0x18, ZIMG+0x19, ZIMG+0x1A, ZIMG+0x1B, COMP, COMP+1, COMP+2, COMP+3}
# recompute actual new gzip length by finding end of DEFLATE stream
d = zlib.decompressobj(16 + zlib.MAX_WBITS)
d.decompress(v2[GZ:])
consumed = len(v2) - GZ - len(d.unused_data)
print("   new gzip consumed=%#x (orig %#x); tail after gzip identical=%s"
      % (consumed, ORIG_GZ_LEN, v2[GZ+consumed:DATA_END] == orig[GZ+consumed:DATA_END]))
allowed = set(range(GZ, GZ + consumed)) | {ZIMG+4, ZIMG+5, ZIMG+6, ZIMG+7,
            ZIMG+0x18, ZIMG+0x19, ZIMG+0x1A, ZIMG+0x1B, COMP, COMP+1, COMP+2, COMP+3}
stray = [i for i in diffs if i not in allowed]
print("   changed bytes=%d ; outside gzip/CRC/comp=%d %s" % (len(diffs), len(stray), [hex(x) for x in stray[:8]]))

# mtd6 slice sanity
m = open(DS + "mtd6_new_v2.bin", "rb").read()
print("   mtd6_new_v2.bin size=%#x matches flash slice=%s" % (len(m), m == v2[0x700000:0xA20000]))
