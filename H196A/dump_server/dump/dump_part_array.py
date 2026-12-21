#!/usr/bin/env python3
import struct
BASE = r"Z:\VMShare\Router\H196A\\"
k = open(BASE + "dump_server\\kernel_decompressed.bin", "rb").read()
LOAD = 0xC0008000
start = 0x436750
for n in range(14):
    o = start + n * 32
    ch = k[o:o + 32]
    nameptr = struct.unpack_from("<I", ch, 0)[0]
    size, off = struct.unpack_from("<QQ", ch, 8)
    mask = struct.unpack_from("<I", ch, 24)[0]
    # resolve name
    so = nameptr - LOAD if 0 <= nameptr - LOAD < len(k) else -1
    name = k[so:k.find(b"\x00", so)].decode('latin1') if so >= 0 else "?"
    print("entry %2d @%#x name=%-14s size=%#010x off=%#010x mask=%#x extra=%s"
          % (n, o, name, size, off, mask, ch[28:].hex()))
print("\nraw region:")
for off in range(start, start + 16 * 32, 16):
    ch = k[off:off + 16]
    print("%06x %s |%s|" % (off, ch.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in ch)))
