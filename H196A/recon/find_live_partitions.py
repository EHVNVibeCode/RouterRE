r"""Tim bang phan vung trong dump live P5_MUL cua router dang chay."""
import re
import struct

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
d = open(P, "rb").read()
print("size", len(d))

WORDS = [b"Whole flash", b"Bootloader", b"tag", b"wifi", b"usercfg",
         b"defcfg", b"kernel1", b"kernel2", b"rootfs", b"other",
         b"mtdparts", b"phy_partition", b"mtd_ids", b"rootfs1"]
for w in WORDS:
    hits = [m.start() for m in re.finditer(re.escape(w), d)]
    if hits:
        print("%-16s %4d  %s" % (w.decode(), len(hits),
              " ".join(hex(h) for h in hits[:24])))

print("\n=== kernel1 uImage header ===")
for ko in (0x700020, 0x2000020):
    magic, hcrc, ts, dsz, load, ep, dcrc = struct.unpack(">7I", d[ko:ko + 28])
    os_, arch, typ, comp = d[ko + 28:ko + 32]
    print("@%#x dsz=%d load=%#x ep=%#x comp=%d os=%d arch=%d type=%d dcrc=%#x hcrc=%#x"
          % (ko, dsz, load, ep, comp, os_, arch, typ, dcrc, hcrc))

# find offset/size pairs anywhere in each kernel payload
KNOWNOFF = [0x000000, 0x100000, 0x200000, 0x300000, 0x500000,
            0x700000, 0xA20000, 0x2000000, 0x3100000]
KNOWNSIZE = [0x100000, 0x200000, 0x320000, 0xF40000, 0x4F00000]
print("\n=== quan he offset/size trong kernel / bootloader ===")
for label, base, end in [("UBOOT", 0, 0x100000),
                         ("KERNEL1", 0x700020 + 64, 0x700020 + 64 + 3153030),
                         ("KERNEL2", 0x2000020 + 64, 0x2000020 + 64 + 3153030)]:
    img = d[base:end]
    print("--", label, "len", len(img))
    for off in KNOWNOFF:
        for size in KNOWNSIZE:
            pat = struct.pack("<II", off, size)
            hits = []
            i = img.find(pat)
            while i != -1 and len(hits) < 6:
                hits.append(base + i)
                i = img.find(pat, i + 1)
            if hits:
                print("  off=%#08x size=%#08x -> %s" % (off, size, " ".join(hex(h) for h in hits)))
