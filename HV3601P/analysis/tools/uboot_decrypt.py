import os, struct, re, math, collections
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")

def aes_ecb_dec(data, key):
    from Crypto.Cipher import AES
    c = AES.new(key, AES.MODE_ECB)
    n = len(data) // 16 * 16
    return c.decrypt(data[:n])

def show(b, base=0, n=256, tag=""):
    print("--- %s ---" % tag)
    for i in range(0, min(n, len(b)), 16):
        seg = b[i:i+16]
        print("  %08x  %-47s  %s" % (base+i, seg.hex(' '),
              ''.join(chr(c) if 32 <= c < 127 else '.' for c in seg)))

KEY = b"HV3601P9ad923b86"

# ---- mtd2 tag ----
d2 = open(os.path.join(R, "router_live", "mtd2_tag.bin"), "rb").read()
print("="*70)
print("mtd2 non-FF region 0x0..0x2b0")
show(d2, 0, 0x2b0, "mtd2 tag")

# ---- mtd1 decrypt attempts ----
d1 = open(os.path.join(R, "router_live", "mtd1_Bootloader.bin"), "rb").read()
print("="*70)
for off in (0, 0x20000, 0x90000, 0xc0000):
    blk = d1[off:off+0x400]
    dec = aes_ecb_dec(blk, KEY)
    print("\n### mtd1 off 0x%x AES-ECB decrypt ###" % off)
    show(dec, off, 0x100, "dec")
    # ascii runs
    for m in re.finditer(rb"[ -~]{5,}", dec):
        print("    str @%08x %s" % (off+m.start(), m.group().decode('latin1')))

# ---- search decrypted mtd1 for U-Boot strings ----
print("="*70)
print("search whole mtd1 (ECB-dec) for markers")
big = aes_ecb_dec(d1, KEY)
for pat in [b"U-Boot", b"bootcmd", b"versioninfo", b"bootdelay", b"ZTE", b"HV3601", b"upgrade", b"0xCCCCCCCC", b"bad"]:
    idx = []
    s = 0
    while True:
        i = big.find(pat, s)
        if i < 0: break
        idx.append(i); s = i+1
    print("  %-14s %s" % (pat, [hex(x) for x in idx[:8]]))

open(os.path.join(OUT, "mtd1_dec_ecb.bin"), "wb").write(big)
print("wrote mtd1_dec_ecb.bin", len(big))
