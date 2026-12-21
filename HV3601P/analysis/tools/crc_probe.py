import zlib, os, struct, hashlib
R = r"Z:\VMShare\Router"
OUT = os.path.join(R,"analysis","out")

def crc(b): return zlib.crc32(b)&0xffffffff

full = open(os.path.join(R,"dumps_programmer","new_dump.bin"),"rb").read()
print("full len", hex(len(full)))
plain = open(os.path.join(R,"router_live","mtd8_rootfs.bin"),"rb").read()
print("mtd8 plain len", hex(len(plain)), "crc", hex(crc(plain)))
dec = open(os.path.join(OUT,"mtd8_decrypted_with_key.bin"),"rb").read()
print("mtd8 decrypted len", hex(len(dec)), "crc", hex(crc(dec)))

A = full[0xA60000:0xA60000+0x1040000]
B = full[0x2860000:0x2860000+0x1040000]
print("A cipher crc", hex(crc(A)), "B cipher crc", hex(crc(B)), "A==B", A==B)
print("target @0x48 = 0x5b3f945d")
print("plain==dec", plain==dec)

patched_plain = open(os.path.join(OUT,"mtd8_rootfs_patched.bin"),"rb").read()
print("patched plain crc", hex(crc(patched_plain)), "len", hex(len(patched_plain)))
pc = open(os.path.join(OUT,"patched_rootfs_cipher_full.bin"),"rb").read()
print("patched cipher crc", hex(crc(pc)), "len", hex(len(pc)))
print("patched cipher vs B", pc==B)

# other header fields
hA = open(os.path.join(OUT,"bankA_meta_0x1AA0000.bin"),"rb").read()
hB = open(os.path.join(OUT,"bankB_meta_0x38A0000.bin"),"rb").read()
for nm,h in [("A",hA),("B",hB)]:
    f=struct.unpack_from("<16I",h,0x30)
    print(nm,"@0x30..", [hex(x) for x in f])
    print(nm,"tail", [hex(x) for x in struct.unpack_from("<4I",h,0x1f0)])

# kernel crc
kA = full[0x700000:0x700000+0x360000]
kB = full[0x2500000:0x2500000+0x360000]
print("kA crc",hex(crc(kA)),"kB crc",hex(crc(kB)),"eq",kA==kB)
kp = open(os.path.join(OUT,"kernel_plain.bin"),"rb").read()
print("kernel_plain crc",hex(crc(kp)),"len",hex(len(kp)))

# uImage sizes
print("0x34d8f0 =", 0x34d8f0, " 0x360314 =", 0x360314, " 0x334 =", 0x334)
print("mtd6 kernel file size", len(open(os.path.join(R,'router_live','mtd6_kernel1.bin'),'rb').read()))
