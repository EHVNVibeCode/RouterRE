#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_kernel_patch2.py -- ban thi nghiem (sentinel) cho kernel HV3601P V9.2.

Muc dich: phan biet 2 gia thuyet khi `other` runtime van 0x200000:
  (A) kernel dang chay KHONG phai ban patch  -> sua duong nap kernel
  (B) kernel co patch nhung bi ghi de luc boot -> tim code ghi de

Cach lam: va 2 cho trong cung mot Image
  1. entry[11].size (other) = 0x2C00000  (muc tieu that)
  2. chuoi linux_banner "4.1.25" -> "4.1.99"  (sentinel, xem /proc/version)

Sau reboot:
  - /proc/version = 4.1.99  => ban patch CO chay (gia thuyet B)
  - /proc/version = 4.1.25  => ban patch KHONG chay (gia thuyet A)

Khong ghi flash. Chi tao file trong analysis/out.
"""
import hashlib
import os
import struct
import zlib

from Crypto.Cipher import AES

import build_kernel_patch as bk

OUT = bk.OUT
SENT_OFF = 0x45a07a          # vi tri "4.1.25" trong linux_banner (vmlinux.bin)
SENT_OLD = b'4.1.25'
SENT_NEW = b'4.1.99'


def main():
    vml = bytearray(open(bk.VML, 'rb').read())
    assert len(vml) == 0x68e040
    orig_plain = open(bk.KERN_PLAIN, 'rb').read()
    assert len(orig_plain) == bk.KPART

    # self-check anh goc
    gz_orig = orig_plain[bk.ZOFF + bk.GZOFF:bk.ZOFF + bk.ZEND]
    assert zlib.decompressobj(31).decompress(gz_orig) == bytes(vml)

    # --- patch 1: entry[11].size ---
    cur = struct.unpack_from('<Q', vml, bk.PATCH_OFF)[0]
    assert cur == 0x200000, hex(cur)
    struct.pack_into('<Q', vml, bk.PATCH_OFF, bk.NEW_OTHER_SIZE)

    # --- patch 2: sentinel banner ---
    assert bytes(vml[SENT_OFF:SENT_OFF + 6]) == SENT_OLD
    vml[SENT_OFF:SENT_OFF + 6] = SENT_NEW
    print('OK  banner %s -> %s @ vmlinux 0x%x' %
          (SENT_OLD.decode(), SENT_NEW.decode(), SENT_OFF))

    # --- zImage / uImage ---
    gz = bk.gzip_pack(bytes(vml))
    print('gzip moi %d bytes (vung cu %d)' % (len(gz), bk.GZEND - bk.GZOFF))
    assert bk.GZOFF + len(gz) <= bk.GZEND

    z = bytearray(orig_plain[bk.ZOFF:bk.ZOFF + bk.GZOFF])
    z += gz
    z += b'\x00' * (bk.GZEND - len(z))
    assert len(z) == bk.GZEND
    z += orig_plain[bk.ZOFF + bk.GZEND:bk.ZOFF + bk.ZEND]
    assert len(z) == bk.ZEND
    assert z[0x24] == 0x18 and struct.unpack_from('<I', z, 0x24)[0] == 0x016f2818
    assert struct.unpack_from('<I', z, 0x2c)[0] == bk.ZEND
    z += orig_plain[bk.ZOFF + bk.ZEND:bk.ZOFF + bk.ZEND + bk.DTBSZ]
    assert len(z) == 0x34d8ae
    assert bytes(z[bk.ZEND:]) == bytes(orig_plain[bk.ZOFF + bk.ZEND:bk.ZOFF + bk.ZEND + bk.DTBSZ])

    hdr = bytearray(orig_plain[bk.UIHOFF:bk.UIHOFF + 0x40])
    bk.pb32(hdr, 0x04, 0)
    bk.pb32(hdr, 0x0c, 0x34d8ae)
    bk.pb32(hdr, 0x18, bk.crc(z))
    bk.pb32(hdr, 0x04, bk.crc(hdr))

    plain = bytearray(orig_plain[:bk.PREFIX_LEN]) + hdr + z
    plain += b'\xff' * (bk.KPART - len(plain))
    assert len(plain) == bk.KPART

    cipher = AES.new(bk.KEY, AES.MODE_ECB).encrypt(bytes(plain))
    raw = cipher[:0x34d910] + b'\x00' * (bk.KPART - 0x34d910)

    # --- roundtrip ---
    assert AES.new(bk.KEY, AES.MODE_ECB).decrypt(cipher) == bytes(plain)
    dec = zlib.decompressobj(31).decompress(bytes(plain[bk.ZOFF + bk.GZOFF:bk.ZOFF + bk.ZEND]))
    assert dec == bytes(vml)
    assert struct.unpack_from('<Q', dec, bk.PATCH_OFF)[0] == bk.NEW_OTHER_SIZE
    assert dec[SENT_OFF:SENT_OFF + 6] == SENT_NEW
    print('OK  roundtrip: entry[11].size=%#x banner=%s' %
          (struct.unpack_from('<Q', dec, bk.PATCH_OFF)[0],
           dec[SENT_OFF:SENT_OFF + 6].decode()))

    os.makedirs(OUT, exist_ok=True)
    for name, data in (
            ('kernel1_sentinel_plain.bin', bytes(plain)),
            ('kernel1_sentinel_cipher.bin', cipher),
            ('kernel1_sentinel_raw.bin', raw)):
        p = os.path.join(OUT, name)
        open(p, 'wb').write(data)
        print('    wrote %-30s %8d  sha=%s' %
              (name, len(data), hashlib.sha256(data).hexdigest()[:16]))


if __name__ == '__main__':
    main()
