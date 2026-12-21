import os, struct, zlib, hashlib
R = r"Z:\VMShare\Router"
OUT = os.path.join(R, "analysis", "out")
def crc(b): return zlib.crc32(b) & 0xffffffff
def sha(b): return hashlib.sha256(b).hexdigest()

full = open(os.path.join(R, "dumps_programmer", "new_dump.bin"), "rb").read()

items = {
 "blk129_patched": ("block129_cipher.bin", 0x3880000, 0x20000),
 "blk129_origA":   ("block129_cipher_orig.bin", 0x1A80000, 0x20000),
 "hdrA_orig":      ("hdrblockA_full.bin", 0x1AA0000, 0x20000),
 "hdrB_orig":      ("hdrblockB_full.bin", 0x38A0000, 0x20000),
 "hdrB_payload":   ("payload_hdrB_full.bin", 0x38A0000, 0x20000),
 "hdrA_payload":   ("payload_hdrA_full.bin", 0x1AA0000, 0x20000),
}
for name, (fn, off, n) in items.items():
    p = os.path.join(OUT, fn)
    if not os.path.exists(p):
        print(name, "MISSING", fn); continue
    d = open(p, "rb").read()
    ref = full[off:off+n]
    print("%-14s %-26s len=%d sha=%s" % (name, fn, len(d), sha(d)[:16]))
    print("               crc=%08x  equals_flash=%s" % (crc(d), d == ref))
    if d != ref:
        diffs = [i for i in range(min(len(d), len(ref))) if d[i] != ref[i]]
        print("               diffs=%d first=%s last=%s" % (len(diffs),
              [hex(x) for x in diffs[:12]], [hex(x) for x in diffs[-4:]]))
    if len(d) >= 0x200:
        print("               @0x40=%08x @0x44=%08x @0x48=%08x @0x4c=%08x @0x1f0=%08x @0x1f4=%08x @0x1f8=%08x @0x1fc=%08x"
              % (struct.unpack_from("<I",d,0x40)[0], struct.unpack_from("<I",d,0x44)[0],
                 struct.unpack_from("<I",d,0x48)[0], struct.unpack_from("<I",d,0x4c)[0],
                 struct.unpack_from("<I",d,0x1f0)[0], struct.unpack_from("<I",d,0x1f4)[0],
                 struct.unpack_from("<I",d,0x1f8)[0], struct.unpack_from("<I",d,0x1fc)[0]))
        print("               selfcrc[0:1fc]=%08x  match=%s" % (crc(d[0:0x1fc]), crc(d[0:0x1fc]) == struct.unpack_from("<I",d,0x1fc)[0]))

print()
print("original block129 B crc:", hex(crc(full[0x3880000:0x3880000+0x20000])))
print("patched block129     crc:", hex(crc(open(os.path.join(OUT,'block129_cipher.bin'),'rb').read())))
print("header B @0x48 orig:", hex(struct.unpack_from('<I', full, 0x38A0000+0x48)[0]))
