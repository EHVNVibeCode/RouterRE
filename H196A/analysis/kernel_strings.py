r"""Tim chuoi dang ten phan vung trong kernel image (moi bank)."""
import re

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
d = open(P, "rb").read()
for label, ko in [("KERNEL1", 0x700020), ("KERNEL2", 0x2000020)]:
    payload = d[ko + 64:ko + 64 + 3153030]
    print("=" * 70)
    print(label, "len", len(payload))
    pats = ["flash", "cfg", "kernel", "rootfs", "whole", "bootloader", "partition",
            "mtd", "nand", "mtdparts", "usercfg", "defcfg", "wifi", "tag"]
    for p in pats:
        hits = [m.start() for m in re.finditer(re.escape(p.encode()), payload, re.I)]
        if hits:
            print(" %-12s %4d first %s" % (p, len(hits), " ".join(hex(h) for h in hits[:15])))
    # print actual strings containing cfg/flash/partition
    print("--- strings ---")
    n = 0
    for m in re.finditer(rb"[\x20-\x7e]{5,}", payload):
        s = m.group().decode("latin1")
        low = s.lower()
        if any(k in low for k in ["cfg", "flash", "partition", "mtdparts", "whole", "bootloader", "rootfs", "kernel1", "kernel2"]):
            print("  %#08x %r" % (ko + 64 + m.start(), s[:160]))
            n += 1
            if n > 120:
                break
