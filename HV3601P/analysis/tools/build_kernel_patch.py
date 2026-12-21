#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_kernel_patch.py -- va bang partition 'other' trong kernel Image va
rebuild zImage/uImage/partition (plaintext + ciphertext) cho HV3601P V9.2.

Chien luoc AN TOAN: giu NGUYEN layout zImage/uImage:
  - gzip moi duoc nen o level 8, ngan hon ban goc, duoc pad 0x00 cho vua
    dung 0x34beea (ket thuc gzip goc).
  - zImage end (0x34bf28), vi tri DTB (0x34bf88), kich thuoc uImage
    (0x34d8ae) va trailer 62 byte giu nguyen BYTE-IDENTICAL.
  - Chi doi: noi dung gzip, dcrc/hcrc cua uImage, @0x3c va @0x1fc cua
    version header.

Khong ghi flash. Chi tao file trong analysis/out.
"""
import hashlib
import os
import struct
import sys
import zlib
from Crypto.Cipher import AES

R = r'Z:\VMShare\Router'
OUT = os.path.join(R, 'analysis', 'out')
VML = os.path.join(R, 'router_live', 'vmlinux.bin')
KERN_PLAIN = os.path.join(R, 'router_live', 'mtd6_kernel1_dec.bin')
DUMP = os.path.join(R, 'dumps_programmer', 'new_dump.bin')

KEY = b'HV3601P9ad923b86'
BASE = 0xc0008000
KPART = 0x360000
PREFIX_LEN = 0x20
UIHOFF = 0x20
ZOFF = 0x60
GZOFF = 0x65a8
GZEND = 0x34beea          # ket thuc gzip ban goc (zImage coords)
ZEND = 0x34bf28           # ket thuc zImage = bat dau DTB
DTBSZ = 0x1986

PATCH_ADDR = 0xc04624c0
PATCH_OFF = PATCH_ADDR - BASE
NEW_OTHER_SIZE = 0x2C00000

GZIP_LEVEL = 8
GZIP_MEMLEVEL = 8


def crc(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def p32(b, o, v):
    struct.pack_into('<I', b, o, v)


def pb32(b, o, v):
    """Ghi big-endian (uImage header)."""
    struct.pack_into('>I', b, o, v)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def gzip_pack(data):
    co = zlib.compressobj(GZIP_LEVEL, zlib.DEFLATED, 31, GZIP_MEMLEVEL)
    out = bytearray(co.compress(data) + co.flush())
    out[8] = 0x02      # XFL = max compression (giong ban goc)
    out[9] = 0x03      # OS  = Unix (giong ban goc)
    return bytes(out)


def build(patch=True):
    vml = bytearray(open(VML, 'rb').read())
    if len(vml) != 0x68e040:
        raise SystemExit('vmlinux.bin size la %#x' % len(vml))
    orig_plain = open(KERN_PLAIN, 'rb').read()
    assert len(orig_plain) == KPART

    # ---------------- self-check anh goc ----------------
    gz_orig = orig_plain[ZOFF + GZOFF:ZOFF + ZEND]
    dec = zlib.decompressobj(31).decompress(gz_orig)
    if dec != bytes(vml):
        raise SystemExit('self-check: gzip goc khong giai nen dung vmlinux.bin')
    print('OK  gzip goc -> Image %d bytes' % len(dec))
    ui_orig = orig_plain[UIHOFF:UIHOFF + 0x40]
    h0 = bytearray(ui_orig)
    pb32(h0, 0x04, 0)
    assert crc(h0) == struct.unpack_from('>I', ui_orig, 0x04)[0], 'hcrc goc sai'
    assert crc(orig_plain[UIHOFF + 0x40:UIHOFF + 0x40 + 0x34d8ae]) == \
        struct.unpack_from('>I', ui_orig, 0x18)[0], 'dcrc goc sai'
    print('OK  uImage goc dcrc=%08x hcrc=%08x' %
          (struct.unpack_from('>I', ui_orig, 0x18)[0],
           struct.unpack_from('>I', ui_orig, 0x04)[0]))

    # ---------------- va bang partition ----------------
    cur = struct.unpack_from('<Q', vml, PATCH_OFF)[0]
    print('entry[11].size truoc = %#x' % cur)
    if cur != 0x200000:
        raise SystemExit('size khong nhu mong doi: %#x' % cur)
    if patch:
        struct.pack_into('<Q', vml, PATCH_OFF, NEW_OTHER_SIZE)
    print('entry[11].size sau   = %#x' % struct.unpack_from('<Q', vml, PATCH_OFF)[0])
    assert 0x4300000 + NEW_OTHER_SIZE <= 0x6F00000   # khong cham cuInformbin

    # ---------------- zImage / uImage moi ----------------
    gz = gzip_pack(bytes(vml))
    print('gzip moi: %d bytes (truoc %d, du %d)' %
          (len(gz), GZEND - GZOFF, GZEND - GZOFF - len(gz)))
    if GZOFF + len(gz) > GZEND:
        raise SystemExit('gzip moi khong vua vung cu')
    z = bytearray(orig_plain[ZOFF:ZOFF + GZOFF])
    z += gz
    z += b'\x00' * (GZEND - len(z))          # pad 0x00 toi ket thuc gzip goc
    assert len(z) == GZEND
    z += orig_plain[ZOFF + GZEND:ZOFF + ZEND]  # trailer 62 byte NGUYEN BAN
    assert len(z) == ZEND
    # zImage end van la 0x34bf28; DTB copy nguyen
    assert u32(z, 0x2c) == ZEND
    assert z[0x24] == 0x18 and u32(z, 0x24) == 0x016f2818
    dtb = orig_plain[ZOFF + ZEND:ZOFF + ZEND + DTBSZ]
    assert dtb[:4] == b'\xd0\x0d\xfe\xed'
    z += dtb
    assert len(z) == 0x34d8ae
    assert bytes(z[ZEND:]) == bytes(orig_plain[ZOFF + ZEND:ZOFF + ZEND + DTBSZ])
    # trailer giu nguyen tuyet doi
    assert bytes(z[GZEND:ZEND]) == bytes(orig_plain[ZOFF + GZEND:ZOFF + ZEND])
    print('OK  trailer 62 byte + DTB giu nguyen')

    hdr = bytearray(ui_orig)
    pb32(hdr, 0x04, 0)
    pb32(hdr, 0x0c, 0x34d8ae)
    pb32(hdr, 0x18, crc(z))
    pb32(hdr, 0x04, crc(hdr))
    print('OK  uImage moi dcrc=%08x hcrc=%08x' %
          (struct.unpack_from('>I', hdr, 0x18)[0],
           struct.unpack_from('>I', hdr, 0x04)[0]))

    plain = bytearray(orig_plain[:PREFIX_LEN]) + hdr + z
    plain += b'\xff' * (KPART - len(plain))
    assert len(plain) == KPART
    print('OK  partition plaintext %d bytes (tail 0xFF %d)' %
          (KPART, KPART - PREFIX_LEN - 0x40 - 0x34d8ae))

    cipher = AES.new(KEY, AES.MODE_ECB).encrypt(bytes(plain))

    # ---------------- version header ----------------
    full = open(DUMP, 'rb').read(0x1AA0200)
    hdr_orig = bytearray(full[0x1AA0000:0x1AA0200])
    ui_len = u32(hdr_orig, 0x34)
    raw_orig = AES.new(KEY, AES.MODE_ECB).encrypt(orig_plain)
    assert ui_len == 0x34d8f0
    assert crc(raw_orig[0x20:0x20 + ui_len]) == u32(hdr_orig, 0x3c)
    assert crc(hdr_orig[:0x1fc]) == u32(hdr_orig, 0x1fc)
    print('OK  self-check version header (@0x3c, @0x1fc)')

    hdr_new = bytearray(hdr_orig)
    p32(hdr_new, 0x3c, crc(cipher[0x20:0x20 + ui_len]))
    p32(hdr_new, 0x1fc, crc(hdr_new[:0x1fc]))
    print('OK  header moi @0x3c=%08x @0x1fc=%08x (cu %08x/%08x)' %
          (u32(hdr_new, 0x3c), u32(hdr_new, 0x1fc),
           u32(hdr_orig, 0x3c), u32(hdr_orig, 0x1fc)))
    diff = [i for i in range(0x200) if hdr_new[i] != hdr_orig[i]]
    print('    header bytes thay doi: %s' % [hex(i) for i in diff])

    os.makedirs(OUT, exist_ok=True)
    tag = 'patched' if patch else 'selfcheck'
    for name, data in (('vmlinux_%s.bin' % tag, bytes(vml)),
                       ('kernel1_%s_plain.bin' % tag, bytes(plain)),
                       ('kernel1_%s_cipher.bin' % tag, cipher),
                       ('versionhdrA_%s.bin' % tag, bytes(hdr_new)),
                       ('headerblkA_%s.bin' % tag,
                        bytes(hdr_new) + b'\xff' * (0x20000 - 0x200))):
        p = os.path.join(OUT, name)
        open(p, 'wb').write(data)
        print('    wrote %-30s %8d  sha=%s' % (name, len(data), sha(data)[:16]))

    # ---------------- roundtrip ----------------
    assert AES.new(KEY, AES.MODE_ECB).decrypt(cipher) == bytes(plain)
    gz2 = bytes(plain[ZOFF + GZOFF:ZOFF + ZEND])
    dec2 = zlib.decompressobj(31).decompress(gz2)
    assert dec2 == bytes(vml), 'gunzip moi khong roundtrip'
    assert struct.unpack_from('<Q', dec2, PATCH_OFF)[0] == \
        (NEW_OTHER_SIZE if patch else 0x200000)
    print('OK  roundtrip: decrypt + gunzip, entry[11].size = %#x' %
          struct.unpack_from('<Q', dec2, PATCH_OFF)[0])
    return True


if __name__ == '__main__':
    if '--selfcheck' in sys.argv:
        print('=== SELF-CHECK (khong va) ===')
        build(patch=False)
    else:
        print('=== BUILD PATCH ===')
        build(patch=True)
