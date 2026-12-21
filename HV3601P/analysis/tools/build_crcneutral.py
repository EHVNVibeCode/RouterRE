import os, struct, zlib, hashlib
from Crypto.Cipher import AES
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
KEY = b"HV3601P9ad923b86"
def crc(b): return zlib.crc32(b) & 0xffffffff
def aes_enc(b):
    return AES.new(KEY, AES.MODE_ECB).encrypt(b[:len(b)//16*16])
def aes_dec(b):
    return AES.new(KEY, AES.MODE_ECB).decrypt(b[:len(b)//16*16])

full = open(os.path.join(R,"dumps_programmer","new_dump.bin"),"rb").read()
P0 = open(os.path.join(R,"router_live","mtd8_rootfs.bin"),"rb").read()
C0 = full[0xA60000:0xA60000+0x1040000]
TARGET = crc(C0)
print("target rootfs cipher CRC = 0x%08x" % TARGET)

blk_p = open(os.path.join(OUT,"block129_plain.bin"),"rb").read()
blk_c = aes_enc(blk_p)
# reconstruct full patched ciphertext
C = bytearray(C0)
C[0x1020000:0x1040000] = blk_c
print("patched(full) CRC before fix = 0x%08x" % crc(bytes(C)))

# solve last 4 bytes so that crc(prefix + suffix) == TARGET
prefix = bytes(C[:-4])
zero = struct.pack("<I", 0)
base = crc(prefix + zero)
basis = []
for i in range(32):
    s = struct.pack("<I", 1 << i)
    basis.append(crc(prefix + s) ^ base)
d = TARGET ^ base
print("need delta = 0x%08x" % d)

# Gaussian elimination over GF(2): rows = bits, cols = unknowns
rows = []
for r in range(32):
    coeff = 0
    for i in range(32):
        if (basis[i] >> r) & 1:
            coeff |= (1 << i)
    rows.append([coeff, (d >> r) & 1])
# eliminate
pivot_col = []
r = 0
for col in range(32):
    piv = None
    for rr in range(r, 32):
        if (rows[rr][0] >> col) & 1:
            piv = rr; break
    if piv is None: continue
    rows[r], rows[piv] = rows[piv], rows[r]
    for rr in range(32):
        if rr != r and ((rows[rr][0] >> col) & 1):
            rows[rr][0] ^= rows[r][0]
            rows[rr][1] ^= rows[r][1]
    pivot_col.append(col)
    r += 1
    if r == 32: break
# check consistency
for rr in range(r, 32):
    if rows[rr][0] == 0 and rows[rr][1] == 1:
        raise SystemExit("NO SOLUTION (rank %d)" % r)
sol = 0
for rr in range(r):
    col = pivot_col[rr]
    if rows[rr][1]:
        sol |= (1 << col)
suffix = struct.pack("<I", sol)
print("solved suffix value = 0x%08x" % sol)
assert crc(prefix + suffix) == TARGET, hex(crc(prefix+suffix))
C[-4:] = suffix
assert crc(bytes(C)) == TARGET
print("final CRC = 0x%08x OK" % crc(bytes(C)))

new_blk = bytes(C[0x1020000:0x1040000])
open(os.path.join(OUT,"block129_cipher_crcneutral.bin"),"wb").write(new_blk)
print("wrote block129_cipher_crcneutral.bin sha=%s" % hashlib.sha256(new_blk).hexdigest())

# decrypted view
dec = aes_dec(new_blk)
plain_full = bytearray(P0)
plain_full[0x1020000:0x1040000] = dec
open(os.path.join(OUT,"mtd8_rootfs_crcneutral.bin"),"wb").write(bytes(plain_full))
print("plain text tail last 48:", dec[-48:].hex(' '))
print("plain non-FF after 0x1c3c3:", [hex(i) for i in range(0x1c3c4,0x20000) if dec[i]!=0xff][:20])
print("plain full crc = 0x%08x" % crc(bytes(plain_full)))
# check fake 1985 in junk tail
for i in range(0x1c3c4, 0x20000-1):
    if dec[i]==0x85 and dec[i+1]==0x19 and (i%4==0):
        print("WARN fake magic at block off 0x%x" % i)
print("done")
