a = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read(0x100000)
b = open(r"Z:\VMShare\Router\H196A\dump_server\low4m_now.bin", "rb").read(0x100000)
for off in range(0xBFF00, 0xC0400, 16):
    x, y = a[off:off + 16], b[off:off + 16]
    if x != y:
        print("%06x OLD %s |%s|" % (off, x.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in x)))
        print("      NOW %s |%s|" % (y.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in y)))
