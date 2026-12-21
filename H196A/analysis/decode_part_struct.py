r"""Giai ma struct phan vung o 0x5cd20 trong U-Boot."""
import struct

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
d = open(P, "rb").read(0x100000)
BASE = 0x47F00000


def s(off):
    if not (0 <= off < len(d)):
        return ""
    e = d.find(b"\x00", off, off + 80)
    if e < 0:
        e = off + 80
    raw = d[off:e]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in raw)


for start, end in [(0x5ccf0, 0x5cec0), (0x5cd20, 0x5cdc0)]:
    print("=" * 90)
    print("region %#x..%#x" % (start, end))
    for o in range(start, end, 16):
        words = struct.unpack_from("<4I", d, o)
        cells = []
        for w in words:
            extra = ""
            if BASE <= w < BASE + len(d):
                extra = " -> %r" % s(w - BASE)
            cells.append("%08x%s" % (w, extra))
        print("  %06x  %s" % (o, "  ".join(cells)))
