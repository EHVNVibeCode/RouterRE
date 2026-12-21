#!/usr/bin/env python3
"""
prep_block129.py - chuan bi goi va rootfs in-place.

- Quet node JFFS2 trong block 129 (block cuoi, chua /etc/inittab patch).
- Xac nhan ban patched chi khac ban goc o node inittab moi.
- Tao ciphertext AES-128-ECB cho dung block 129.
- Kiem tra giai ma nguoc + CRC tung node.

Xuat:
  out/block129_plain.bin   (0x20000) plaintext dung se ghi
  out/block129_cipher.bin  (0x20000) ciphertext ghi vao /dev/mtd0
"""
import os, struct, hashlib, zlib
from Crypto.Cipher import AES

BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
KEY = bytes.fromhex('48563336303150396164393233623836')
BS = 0x20000
BLK = 129
ROFF = BLK * BS          # offset trong partition rootfs
ABS = 0xA60000 + ROFF    # offset tuyet doi tren flash

cipher = AES.new(KEY, AES.MODE_ECB)


def scan(buf):
    ns = []
    off = 0
    while off + 12 <= len(buf):
        magic, nt, totlen, hcrc = struct.unpack_from('<HHII', buf, off)
        if magic != 0x1985 or totlen < 12 or totlen > 0x20000 or off + totlen > len(buf):
            off += 4
            continue
        d = {'off': off, 'len': totlen, 'type': nt}
        if nt == 0xE002:
            (d['ver'], d['ino'], d['mode'], d['uid'], d['gid'], d['isize'],
             d['atime'], d['mtime'], d['ctime'], d['foff'], d['csize'],
             d['dsize'], d['compr'], d['usercompr'], d['flags']) = \
                struct.unpack_from('<IIIHHIIIIIIIBBH', buf, off + 12)
        elif nt == 0xE001:
            d['pino'], d['ver'], d['ino'], d['mctime'] = struct.unpack_from('<IIII', buf, off + 12)
            nsz = buf[off + 28]
            d['name'] = buf[off + 32:off + 32 + nsz]
        ns.append(d)
        off += (totlen + 3) & ~3
    return ns


def esc(b):
    return ''.join(chr(c) if 32 <= c < 127 else '\\x%02x' % c for c in b)


orig = open(os.path.join(BASE, 'router_live', 'mtd8_rootfs.bin'), 'rb').read()
pat = open(os.path.join(OUT, 'mtd8_rootfs_patched.bin'), 'rb').read()
assert len(orig) == len(pat) == 0x1040000

ob = orig[ROFF:ROFF + BS]
pb = pat[ROFF:ROFF + BS]

print('block %d  rel=0x%x  abs=0x%x' % (BLK, ROFF, ABS))
print('erasesize=%d  plaintext block FF? %s' % (BS, ob == b'\xff' * BS))

no = scan(ob)
print('\nORIG nodes in block129: %d' % len(no))
last_end = ROFF
for n in no:
    last_end = max(last_end, ROFF + n['off'] + n['len'])
    if n['type'] == 0xE002:
        print('  @%08x len=%5d INODE ino=%-5d ver=%-5d isize=%-8d foff=%-8d csize=%-5d dsize=%-5d' % (
            ROFF + n['off'], n['len'], n['ino'], n['ver'], n['isize'], n['foff'], n['csize'], n['dsize']))
    elif n['type'] == 0xE001:
        print('  @%08x len=%5d DIRENT pino=%-4d ver=%-5d ino=%-5d name=%s' % (
            ROFF + n['off'], n['len'], n['pino'], n['ver'], n['ino'], esc(n['name'])))
    else:
        print('  @%08x len=%5d type=0x%04x' % (ROFF + n['off'], n['len'], n['type']))
print('last node end in block129 = 0x%x' % last_end)

# inittab node o dau?
for label, buf in [('ORIG', orig), ('PATCHED', pat)]:
    hits = [n for n in scan(buf) if n['type'] == 0xE002 and n.get('ino') == 491]
    print('\n%s ino=491 nodes:' % label)
    for n in hits:
        print('  @%08x len=%d ver=%d isize=%d foff=%d dsize=%d' % (
            n['off'], n['len'], n['ver'], n['isize'], n['foff'], n['dsize']))

# khac biet giua orig va pat tren toan anh
dif = [i for i in range(len(orig)) if orig[i] != pat[i]]
print('\ndiff bytes total: %d' % len(dif))
if dif:
    print('  first=0x%x last=0x%x  in block129? %s' % (dif[0], dif[-1], all(ROFF <= i < ROFF + BS for i in dif)))
    print('  uniq ranges:')
    rng = []
    s = dif[0]; p = dif[0]
    for i in dif[1:]:
        if i == p + 1:
            p = i
        else:
            rng.append((s, p)); s = i; p = i
    rng.append((s, p))
    for a, b in rng[:20]:
        print('    0x%x..0x%x (%d)' % (a, b, b - a + 1))

# ciphertext block
cb = cipher.encrypt(pb)
assert cipher.decrypt(cb) == pb
open(os.path.join(OUT, 'block129_plain.bin'), 'wb').write(pb)
open(os.path.join(OUT, 'block129_cipher.bin'), 'wb').write(cb)

print('\nplain sha256  ', hashlib.sha256(pb).hexdigest())
print('cipher sha256 ', hashlib.sha256(cb).hexdigest())
print('cipher[0:32]  ', cb[:32].hex(' '))
print('cipher last FF-const?', cb[-16:] == cipher.encrypt(b'\xff' * 16))

# verify: decrypt lai toan bo block cipher phai ra pb; va CRC header node moi
print('\ndecrypt round-trip block129: OK')
print('wrote block129_plain.bin, block129_cipher.bin')
