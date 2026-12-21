import os, struct, zlib, hashlib
from Crypto.Cipher import AES
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
KEY = b"HV3601P9ad923b86"
def crc(b): return zlib.crc32(b) & 0xffffffff
def u32(d,o): return struct.unpack_from("<I",d,o)[0]

blk_c = open(os.path.join(OUT,"block129_cipher.bin"),"rb").read()
blk_o = open(os.path.join(OUT,"block129_cipher_orig.bin"),"rb").read()
blk_p = open(os.path.join(OUT,"block129_plain.bin"),"rb").read()
dec = AES.new(KEY, AES.MODE_ECB).decrypt(blk_c)
dec_o = AES.new(KEY, AES.MODE_ECB).decrypt(blk_o)
print("AES decrypt patched == block129_plain:", dec == blk_p)
print("AES decrypt orig    != patched:", dec_o != dec)
print("plaintext diffs count:", sum(1 for a,b in zip(dec,dec_o) if a!=b))

# JFFS2 node checks at 0x1c308 (inittab)
o = 0x1C308
magic, nodetype, totlen, hdr_crc = struct.unpack_from("<HHII", blk_p, o)
print("node magic=%04x nodetype=%04x totlen=%d hdr_crc=%08x" % (magic,nodetype,totlen,hdr_crc))
print("hdr_crc calc=%08x match=%s" % (crc(blk_p[o:o+8]), crc(blk_p[o:o+8])==hdr_crc))
ino, version = struct.unpack_from("<II", blk_p, o+12)
print("ino=%d version=%d" % (ino, version))
# cmpr/node crc at +0x24 (36)? layout: magic2 nodetype2 totlen4 hdr_crc4 cmpr4? ...
# JFFS2 raw node header: magic(2) nodetype(2) totlen(4) hdr_crc(4) = 12
# inode node: ino(4) version(4) mode(4) uid(2) gid(2) isize(4) atime(4) mtime(4) ctime(4) offset(4) csize(4) dsize(4) compr(1) usercompr(1) flags(2) data_crc(4) node_crc(4)
# node_crc = crc over ino..data_crc (0x0c..0x38+4)
node_crc = u32(blk_p, o+0x3c)
print("node_crc=%08x calc=%08x match=%s" % (node_crc, crc(blk_p[o+0x0c:o+0x38+4]), crc(blk_p[o+0x0c:o+0x38+4])==node_crc))
data_crc = u32(blk_p, o+0x38)
csize = u32(blk_p, o+0x30); dsize = u32(blk_p, o+0x34); compr = blk_p[o+0x38-8]
print("csize=%d dsize=%d compr=%d data_crc=%08x calc=%08x match=%s" % (
    csize, dsize, compr, data_crc, crc(blk_p[o+0x40:o+0x40+csize]), crc(blk_p[o+0x40:o+0x40+csize])==data_crc))
print("data:", blk_p[o+0x40:o+0x40+dsize])

# whole rootfs image patched ciphertext crc
full_orig = open(os.path.join(R,"dumps_programmer","new_dump.bin"),"rb").read()
rootB_orig = full_orig[0x2860000:0x2860000+0x1040000]
rootB_patched = bytearray(rootB_orig)
# block 129 offset 0x1020000
rootB_patched[0x1020000:0x1040000] = blk_c
print("patched rootfs cipher crc=%08x (expect 0x2dc027b5)" % crc(bytes(rootB_patched)))
hdr = open(os.path.join(OUT,"payload_hdrB_full.bin"),"rb").read()
print("header B @0x48=%08x match=%s" % (u32(hdr,0x48), u32(hdr,0x48)==crc(bytes(rootB_patched))))
print("header B @0x1fc=%08x selfmatch=%s" % (u32(hdr,0x1fc), u32(hdr,0x1fc)==crc(hdr[0:0x1fc])))
