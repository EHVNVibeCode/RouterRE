#!/usr/bin/env python3
import struct
import zlib
from Crypto.Cipher import AES

d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
KEY = b"H196Af9ce4ff764f"

# --- 1. xac nhan truong CRC rootfs tai +0x48 ---
rootfs = d[0xA20000:0x1960000]
c = zlib.crc32(rootfs) & 0xFFFFFFFF
print("CRC32(rootfs 0xA20000..0x1960000) = %08x  stored@+0x48 = %08x  MATCH=%s"
      % (c, struct.unpack_from("<I", d, 0x1960048)[0], c == struct.unpack_from("<I", d, 0x1960048)[0]))
print("rootfs len field @+0x40 = %#x  actual = %#x" % (struct.unpack_from("<I", d, 0x1960040)[0], len(rootfs)))

# --- 2. dump them header 0x1E0..0x300 ---
print("\n=== header A 0x1E0..0x300 ===")
for off in range(0x1E0, 0x300, 16):
    ch = d[0x1960000 + off:0x1960000 + off + 16]
    print("%04x  %s  |%s|" % (off, ch.hex(" "), "".join(chr(x) if 32 <= x < 127 else "." for x in ch)))

# --- 3. brute force cac truong khac ---
targets = {"+0x3C": 0x2F886353, "A+0x1FC": 0xAEE0A2AB, "B+0x1FC": 0x765F0FB5}
starts = [0x0, 0x700000, 0x700020, 0x700100, 0x2000000, 0x2000020,
          0xA20000, 0x2320000, 0x1960000, 0x3260000, 0xC0000]
ends = [0x700000, 0x700020, 0x700100, 0xA20000, 0x1960000, 0x1960000 + 0x200,
        0x2000000, 0x2320000, 0x3260000, 0x3260000 + 0x200, 0xC0000, 0x8000000]
inits = [0, 0xFFFFFFFF, 0x700000, 0x2000000, 5]
for name, tgt in targets.items():
    hits = []
    for s in starts:
        for e in ends:
            if e <= s:
                continue
            for init in inits:
                if (zlib.crc32(d[s:e], init) & 0xFFFFFFFF) == tgt:
                    hits.append((s, e, init))
    print("%s tgt=%08x hits=%s" % (name, tgt, hits[:12]))

# --- 4. giai ma blob 0x200 bang AES key ---
blob = d[0x1960200:0x1960280]
print("\nAES-ECB decrypt blob@+0x200:", AES.new(KEY, AES.MODE_ECB).decrypt(blob).hex(" "))
