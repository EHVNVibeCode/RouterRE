r"""Kiem tra xem hash 32 byte o 0x202d4 duoc tinh tu vung nao."""
import hashlib

OLD = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"
UB = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin"
old = open(OLD, "rb").read(0x100000)
ub = open(UB, "rb").read()
H_OFF, H_LEN = 0x202D4, 32
target = ub[H_OFF:H_OFF + H_LEN]
print("target hash bytes:", target.hex())

# raw hexdump around string pointer 0x34d68
print("\n--- bytes at 0x34d68 ---")
for off in (0x34d40, 0x34d60, 0x34d68, 0x34d80):
    print("%#x" % off, old[off:off + 64].hex(" "), "",
          "".join(chr(c) if 32 <= c < 127 else "." for c in old[off:off + 64]))

# try common hash constructions
def seek_hash(buf, name):
    variants = {}
    z = bytearray(buf)
    z[H_OFF:H_OFF + H_LEN] = b"\x00" * H_LEN
    variants["zeroed"] = bytes(z)
    z2 = bytearray(buf)
    z2[H_OFF:H_OFF + H_LEN] = old[H_OFF:H_OFF + H_LEN]
    variants["orig_hash"] = bytes(z2)
    variants["head"] = buf[:H_OFF]
    variants["tail"] = buf[H_OFF + H_LEN:]
    for vn, data in variants.items():
        for algo in ("sha256", "sha1", "md5"):
            h = hashlib.new(algo, data).digest()
            if h[:H_LEN] == target or target[:len(h)] == h:
                print("MATCH", name, vn, algo)
            if vn == "zeroed" and algo == "sha256":
                print("(%s zeroed sha256 = %s)" % (name, h.hex()))

seek_hash(ub, "unlocked")
seek_hash(old, "old")

# maybe hash is sha256 of 0..H_OFF with 41-byte patch applied minus hash
print("\n--- compare: is target == sha256(unlocked[0:H_OFF])? ---")
print(hashlib.sha256(ub[:H_OFF]).hexdigest())
