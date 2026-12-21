r"""Truy vet bang phan vung trong U-Boot qua con tro toi ten partition."""
import re
import struct

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
d = open(P, "rb").read()
UB = d[:0x100000]
BASE = 0x47F00000

names = {}
for w in [b"other", b"kernel1", b"rootfs", b"rootfs1", b"kernel2",
          b"usercfg", b"defcfg", b"wifi", b"tag", b"Bootloader",
          b"Whole flash", b"mtdparts"]:
    for m in re.finditer(re.escape(w), UB):
        names.setdefault(w.decode(), []).append(m.start())

print("=== string offsets & VA ===")
for k, v in names.items():
    print("%-12s %s" % (k, " ".join("%#x(VA %#x)" % (o, BASE + o) for o in v[:12])))

print("\n=== con tro (LE) toi cac VA do trong U-Boot ===")
targets = {}
for k, v in names.items():
    for o in v:
        targets[BASE + o] = k
for off in range(0, 0x100000 - 3):
    val = struct.unpack_from("<I", UB, off)[0]
    if val in targets:
        print("  ptr @file %#06x -> %#08x (%s)" % (off, val, targets[val]))

print("\n=== hex/ASCII quanh 0x56a40..0x56b40 ===")
for o in range(0x56a40, 0x56b40, 16):
    chunk = UB[o:o + 16]
    print("%06x  %s  %s" % (o, chunk.hex(" "),
          "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))

print("\n=== hex/ASCII quanh 0x57c80..0x57e40 ===")
for o in range(0x57c80, 0x57e40, 16):
    chunk = UB[o:o + 16]
    print("%06x  %s  %s" % (o, chunk.hex(" "),
          "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
