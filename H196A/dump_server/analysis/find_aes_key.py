#!/usr/bin/env python3
"""Tim AES-128-ECB key cho rootfs H196A tu cap plain/cipher biet."""
import sys
try:
    from Crypto.Cipher import AES
except ImportError:
    raise SystemExit('can pycryptodome')

P = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd8_decrypted.bin", "rb").read(16)
C = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
C = C[0xA20000:0xA20010]
print("plain", P.hex(), "cipher", C.hex())

# candidate printable 16-byte windows anywhere in flash
cands = set()
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
for i in range(0, len(d) - 16):
    w = d[i:i+16]
    if all(32 <= c < 127 for c in w):
        cands.add(w)
print("printable candidates", len(cands))
for w in cands:
    if AES.new(w, AES.MODE_ECB).encrypt(P) == C:
        print("*** MATCH key", w.hex(), repr(w))
        break
else:
    print("no printable 16B key match")

# common patterns
for k in [b"H196A", b"H196A_A03C", b"V9.0.0P5_MUL", b"<password>", b"<web-password>"]:
    for pad in (b"\x00" * 16, b" " * 16, b"A" * 16):
        kk = (k + pad)[:16]
        if AES.new(kk, AES.MODE_ECB).encrypt(P) == C:
            print("*** MATCH padded", kk.hex())
