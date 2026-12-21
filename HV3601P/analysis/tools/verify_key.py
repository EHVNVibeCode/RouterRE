import os, sys, hashlib, collections
from Crypto.Cipher import AES

KEY = bytes.fromhex('48563336303150396164393233623836')
print('KEY ascii =', KEY.decode('latin1'))
c = AES.new(KEY, AES.MODE_ECB)

ROOT = r'Z:\VMShare\Router'
LIVE = os.path.join(ROOT, 'router_live')
PROG = os.path.join(ROOT, 'dumps_programmer', 'new_dump.bin')

# ---- 1. decrypt full mtd8 from programmer dump and compare with router_live plaintext
P = open(os.path.join(LIVE, 'mtd8_rootfs.bin'), 'rb').read()
D = open(PROG, 'rb').read()
C8 = D[0xA60000:0xA60000 + len(P)]
dec = c.decrypt(C8)
print('\n[1] mtd8 decrypt == router_live plaintext:', dec == P,
      '| len', len(dec), '| sha', hashlib.sha256(dec).hexdigest()[:16], 'vs', hashlib.sha256(P).hexdigest()[:16])
if dec != P:
    ndiff = sum(1 for a, b in zip(dec, P) if a != b)
    first = next((i for i, (a, b) in enumerate(zip(dec, P)) if a != b), None)
    print('    diff bytes', ndiff, 'first at', hex(first) if first is not None else None)

# ---- 2. try decrypting every partition and report magic
PARTS = [
    (1, 'mtd1_Bootloader.bin', 0x0, 0x100000),
    (2, 'mtd2_tag.bin', 0x100000, 0x100000),
    (3, 'mtd3_wifi.bin', 0x200000, 0x100000),
    (4, 'mtd4_usercfg.bin', 0x300000, 0x200000),
    (5, 'mtd5_defcfg.bin', 0x500000, 0x200000),
    (6, 'mtd6_kernel1.bin', 0x700000, 0x360000),
    (7, 'mtd7_kernel2.bin', 0x2500000, 0x360000),
    (8, 'mtd8_rootfs.bin', 0xA60000, 0x1040000),
    (9, 'mtd9_cuInformbin.bin', 0x6F00000, 0x500000),
    (10, 'mtd10_cuInformconf.bin', 0x7900000, 0x100000),
    (11, 'mtd11_other.bin', 0x4300000, 0x200000),
]


def looks(b):
    if b[:2] == b'\x85\x19':
        return 'JFFS2'
    if b[:4] == bytes.fromhex('27051956'):
        return 'uImage'
    if b[:4] == b'\x7fELF':
        return 'ELF'
    if len(b) > 0x28 and b[0x24:0x28] == bytes.fromhex('18286f01'):
        return 'ARM zImage'
    if b[:4] == bytes.fromhex('1f8b08'):
        return 'gzip'
    if b[:6] == bytes.fromhex('fd377a585a00'):
        return 'xz'
    if b[:4] == b'zimg':
        return 'zimg'
    if all(x in (0x00, 0xFF) for x in b[:64]):
        return 'blank'
    return '?'


print('\n[2] decrypt each partition with key:')
print('%-4s %-24s %-10s %-10s %s' % ('mtd', 'file', 'raw_magic', 'dec_magic', 'dec first 24B'))
for idx, fn, off, size in PARTS:
    raw = open(os.path.join(LIVE, fn), 'rb').read()
    # decrypt only complete 16B blocks
    n = len(raw) - (len(raw) % 16)
    d = c.decrypt(raw[:n]) + raw[n:]
    print('%-4d %-24s %-10s %-10s %s' % (idx, fn, raw[:2].hex(), looks(d), d[:24].hex(' ')))

# ---- 3. decrypt kernel and show header
print('\n[3] mtd6 decrypted header (first 128B):')
k = c.decrypt(open(os.path.join(LIVE, 'mtd6_kernel1.bin'), 'rb').read())
for i in range(0, 128, 16):
    print('  %08x  %s  %s' % (i, k[i:i+16].hex(' '), ''.join(chr(x) if 32 <= x < 127 else '.' for x in k[i:i+16])))
print('  zero-run begins at', hex(k.find(b'\x00' * 64)) if k.find(b'\x00' * 64) >= 0 else 'n/a')

# ---- 4. decrypt bootloader
print('\n[4] mtd1 bootloader decrypted header (first 64B):')
b1 = c.decrypt(open(os.path.join(LIVE, 'mtd1_Bootloader.bin'), 'rb').read())
print(' ', b1[:64].hex(' '))
print(' ', ''.join(chr(x) if 32 <= x < 127 else '.' for x in b1[:64]))

with open(os.path.join(ROOT, 'analysis', 'out', 'mtd8_decrypted_with_key.bin'), 'wb') as f:
    f.write(dec)
with open(os.path.join(ROOT, 'analysis', 'out', 'mtd6_decrypted_with_key.bin'), 'wb') as f:
    f.write(k)
print('\nwrote mtd8_decrypted_with_key.bin, mtd6_decrypted_with_key.bin')
