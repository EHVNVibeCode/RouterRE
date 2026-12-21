import os, struct, zlib
from Crypto.Cipher import AES

R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
KEY = b"HV3601P9ad923b86"

def crc(b): return zlib.crc32(b) & 0xffffffff
def u32(d, o): return struct.unpack_from("<I", d, o)[0]
def dec(b): return AES.new(KEY, AES.MODE_ECB).decrypt(b[:len(b)//16*16])

full = open(os.path.join(R, "dumps_programmer", "new_dump.bin"), "rb").read()

# Bank A layout
ABASE = 0x700000
ROOT = ABASE + 0x360000          # 0xA60000
ROOTSZ = 0x1040000
HDR = 0x1AA0000
KERN = ABASE
KERNSZ = 0x360000

hdr = full[HDR:HDR + 0x200]
vals = {o: u32(hdr, o) for o in (0x30, 0x34, 0x38, 0x3c, 0x40, 0x44, 0x48, 0x4c)}
print("header fields:", {hex(k): hex(v) for k, v in vals.items()})
print()

kc = full[KERN:KERN + KERNSZ]
kp = dec(kc)
rc = full[ROOT:ROOT + ROOTSZ]
rp = dec(rc)

cands = {}
cands["crc(kernel cipher 0x360000)"] = crc(kc)
cands["crc(kernel plain  0x360000)"] = crc(kp)
cands["crc(rootfs cipher 0x1040000)"] = crc(rc)
cands["crc(rootfs plain  0x1040000)"] = crc(rp)
cands["crc(kernel cipher 0x34d8f0)"] = crc(kc[:0x34d8f0])
cands["crc(kernel plain  0x34d8f0)"] = crc(kp[:0x34d8f0])
cands["crc(bank kernel+rootfs cipher)"] = crc(full[ABASE:ROOT + ROOTSZ])
cands["crc(header[0:0x30])"] = crc(hdr[0:0x30])
cands["crc(header[0:0x34])"] = crc(hdr[0:0x34])
cands["crc(header[0:0x38])"] = crc(hdr[0:0x38])
cands["crc(header[0:0x3c])"] = crc(hdr[0:0x3c])
cands["crc(header[0:0x40])"] = crc(hdr[0:0x40])
cands["crc(header[0:0x44])"] = crc(hdr[0:0x44])

print("field targets: @0x34=%08x @0x38=%08x @0x3c=%08x @0x44=%08x @0x48=%08x" %
      (vals[0x34], vals[0x38], vals[0x3c], vals[0x44], vals[0x48]))
print()
for name, v in cands.items():
    hits = [hex(o) for o in (0x34, 0x38, 0x3c, 0x44, 0x48) if v == vals[o]]
    print("  %-38s = %08x  %s" % (name, v, ("<== MATCH " + ",".join(hits)) if hits else ""))

# kernel uImage header info
print()
print("kernel first 64 bytes (plain):", kp[:64].hex(' '))
if kp[:4] == b"\x27\x05\x19\x56":
    ih = kp
    (magic, hcrc, time, size, load, ep, dcrc, os_, arch, typ, comp, name) = struct.unpack_from(
        ">IIIIIIIBBBB32s", ih, 0)
    print("uImage: size=%d(0x%x) load=%08x ep=%08x dcrc=%08x comp=%d name=%s" %
          (size, size, load, ep, dcrc, comp, name.split(b'\0')[0]))
    print("uImage size field : 0x%x" % size)
    print("crc(payload)      : 0x%08x  dcrc match=%s" % (crc(ih[64:64 + size]), crc(ih[64:64 + size]) == dcrc))

# actual used length of kernel (last non-FF) in plaintext
last = max(i for i, b in enumerate(kp) if b != 0xff)
print("kernel plain last non-FF offset: 0x%x (region size 0x%x)" % (last, KERNSZ))
