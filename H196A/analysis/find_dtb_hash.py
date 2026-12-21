r"""Tim DTB / ten phan vung trong anh flash sach; kiem tra hash patch U-Boot."""
import struct, re, hashlib

MAIN = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_main128.bin"
d=open(MAIN,"rb").read()

print("=== DTB magic 0xd00dfeed ===")
pat=bytes.fromhex("d00dfeed")
offs=[]; i=d.find(pat)
while i!=-1 and len(offs)<30:
    offs.append(i); i=d.find(pat,i+1)
for o in offs: print("  %08x" % o)

print("\n=== partition-like strings ===")
for w in [b"usercfg",b"defcfg",b"rootfs",b"kernel1",b"kernel2",b"other",
          b"Whole flash",b"Bootloader",b"mtdparts",b"phy_partition",b"mtd_ids"]:
    hits=[m.start() for m in re.finditer(re.escape(w),d)]
    if hits: print("  %-16s %4d first %s" % (w.decode('latin1'),len(hits)," ".join(hex(h) for h in hits[:10])))

print("\n=== 32-byte hash o 0x202d4 ===")
old=open(r"H196A\backups/firmware/H196A_c18_full_128m_flash.bin","rb").read(0x100000)
ub =open(r"H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin","rb").read()
h_old=old[0x202d4:0x202f4]
h_new=ub[0x202d4:0x202f4]
print("  old",h_old.hex())
print("  new",h_new.hex())
print("  sha256(old[0:0x202d4])",hashlib.sha256(old[0:0x202d4]).hexdigest())
print("  sha256(old[0x202f4:])",hashlib.sha256(old[0x202f4:]).hexdigest())
# try hash of image minus hash area
img2=bytearray(old); img2[0x202d4:0x202f4]=b"\0"*32
print("  sha256(old with hash zeroed)",hashlib.sha256(bytes(img2)).hexdigest())
