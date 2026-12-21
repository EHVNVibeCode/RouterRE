r"""Tim bang phan vung dang so trong U-Boot."""
import struct

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
d = open(P, "rb").read(0x100000)

VALS = {
    0x00000000: "start0", 0x00100000: "1M", 0x00200000: "2M",
    0x00300000: "3M", 0x00400000: "4M", 0x00500000: "5M",
    0x00600000: "6M", 0x00700000: "7M/kernel1", 0x00A20000: "A2/rootfs",
    0x00F40000: "F4/rootfs_size", 0x01960000: "196/hdrA",
    0x02000000: "200/kernel2", 0x03200000: "320", 0x03260000: "326/hdrB",
    0x03900000: "390/hdrB_end", 0x06000000: "600/96M", 0x08000000: "800/128M",
    0x00020000: "erase128k", 0x00320000: "32/kernel_size",
    0x00080000: "8/512k", 0x00010000: "1/64k",
}

for val, name in VALS.items():
    pat = struct.pack("<I", val)
    hits = []
    i = d.find(pat)
    while i != -1 and len(hits) < 80:
        if i % 4 == 0:
            hits.append(i)
        i = d.find(pat, i + 1)
    if hits:
        print("%#010x %-16s %3d hits: %s" % (val, name, len(hits),
              " ".join(hex(h) for h in hits[:30])))

print("\n=== context quanh cac vung co nhieu gia tri ===")
for center in [0x4ff00, 0x50600, 0x50e00, 0x51a00, 0x5cd00, 0x61a00, 0x72300]:
    print("-- %#x --" % center)
    for o in range(center, center + 0x80, 16):
        words = struct.unpack_from("<4I", d, o)
        print("  %06x %s  %s" % (o, " ".join("%08x" % w for w in words),
              " | ".join(VALS.get(w, "") for w in words if w in VALS)))
