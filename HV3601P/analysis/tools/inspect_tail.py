import os, struct, zlib, hashlib, sys
from Crypto.Cipher import AES
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
KEY = b"HV3601P9ad923b86"
def crc(b): return zlib.crc32(b) & 0xffffffff

full = open(os.path.join(R,"dumps_programmer","new_dump.bin"),"rb").read()
plain_full = open(os.path.join(R,"router_live","mtd8_rootfs.bin"),"rb").read()
assert len(plain_full) == 0x1040000

root_off = 0xA60000  # bank A rootfs (A==B originally)
C0 = full[root_off:root_off+0x1040000]
P0 = plain_full
print("orig cipher crc", hex(crc(C0)), "orig plain crc", hex(crc(P0)))

# kiem tra tail plaintext
print("plain tail 0x103ffc0..0x1040000:", P0[0x103FFC0:].hex(' '))
print("plain 0x103ff00..0x103ff40:", P0[0x103FF00:0x103FF40].hex(' '))

# patched block129 plaintext
blk_p = open(os.path.join(OUT,"block129_plain.bin"),"rb").read()
print("patched blk129 len", len(blk_p))
# show node region and tail after node
print("node area 0x1c300..0x1c400:", blk_p[0x1C300:0x1C400].hex(' '))
# find last non-FF in patched block
last_nz = max(i for i,b in enumerate(blk_p) if b!=0xff)
print("last non-FF in patched block: 0x%x" % last_nz)
print("tail from last_nz-8:", blk_p[max(0,last_nz-8):last_nz+16].hex(' '))
