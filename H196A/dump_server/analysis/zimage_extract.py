#!/usr/bin/env python3
import struct
import zlib
BASE = r"Z:\VMShare\Router\H196A\\"
d = open(BASE + "backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
ZIMG = 0x700020          # uImage header; zImage data starts +0x40
z = d[ZIMG:ZIMG + 0x301C86]
print("zImage size", hex(len(z)))
print("zImage head", z[:64].hex(" "))
magic, start, end = struct.unpack_from("<III", z, 0x40)
print("zImage magic=%08x start=%08x end=%08x (rel to 0x%X)" % (magic, start, end, ZIMG))

# locate gzip stream inside zImage
gz = z.find(b"\x1f\x8b\x08")
print("gzip at zImage+%#x = flash %#x" % (gz, ZIMG + gz))
print("gzip hdr", z[gz:gz + 16].hex(" "))
dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
k = dec.decompress(z[gz:])
print("decompressed len", hex(len(k)), "eof", dec.eof, "unused", len(dec.unused_data))
open(BASE + "dump_server\\kernel_decompressed.bin", "wb").write(k)

# check partition strings at expected offset (virtual 0xC0514C68 - 0xC0008000)
off = 0xC0514C68 - 0xC0008000
print("expected strings at decompressed +", hex(off), k[off:off + 80])
for s in [b"Whole flash", b"usercfg", b"defcfg", b"kernel1"]:
    print(s, hex(k.find(s)))
