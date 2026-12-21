#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tao ban va CRC-neutral cho firmware P3 (bank A), chi tua 1 block129.

- doc block129 goc da backup
- giai ma AES-128-ECB, them node JFFS2 cap nhat /etc/inittab (ino=492)
- ma hoa lai, chinh 4 byte cuoi de crc32(rootfs) giu nguyen 0xB090D9E3
- khong dong vao header, khong dong vao bank B

Su dung:
  python p3_build_patch.py --selftest     # kiem thuat toan bang ban P4 da chay that
  python p3_build_patch.py                # sinh p3_block129_patched.bin
"""
import argparse
import hashlib
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from jffs2_patch import make_node, scan_nodes  # noqa: E402
from Crypto.Cipher import AES  # noqa: E402

BASE = os.path.dirname(HERE)
ROOT = os.path.dirname(BASE)
OUT = os.path.join(BASE, 'out')
BACKUP = os.path.join(OUT, 'p3_backup')
KEY = b'HV3601P9ad923b86'
BS = 0x20000
TARGET_CRC = 0xB090D9E3
INO = 492
VERSION = 0x7FFFFFFF  # cao hon moi version hien co -> JFFS2 luon chon node nay


def affine(data):
    """Tra ve (basis, c) sao cho crc32(data, s) = XOR(basis[i] if s bit i) ^ c."""
    c = zlib.crc32(data, 0)
    basis = [zlib.crc32(data, 1 << i) ^ c for i in range(32)]
    return basis, c


def solve(basis, c, target):
    """Tim s sao cho crc32(data, s) == target (GF(2), 32 an)."""
    d = target ^ c
    rows = []
    for r in range(32):
        coeff = sum((1 << i) for i in range(32) if (basis[i] >> r) & 1)
        rows.append([coeff, (d >> r) & 1])
    rank = 0
    piv = []
    for col in range(32):
        p = next((rr for rr in range(rank, 32) if (rows[rr][0] >> col) & 1), None)
        if p is None:
            continue
        rows[rank], rows[p] = rows[p], rows[rank]
        for rr in range(32):
            if rr != rank and ((rows[rr][0] >> col) & 1):
                rows[rr][0] ^= rows[rank][0]
                rows[rr][1] ^= rows[rank][1]
        piv.append(col)
        rank += 1
        if rank == 32:
            break
    for rr in range(rank, 32):
        if rows[rr][0] == 0 and rows[rr][1]:
            raise SystemExit('HE CRC VO NGHIEM (rank %d)' % rank)
    sol = sum((1 << piv[rr]) for rr in range(rank) if rows[rr][1])
    return sol


def selftest():
    """Kiem chung thuat toan bang cap block P4 da duoc ghi va boot thanh cong."""
    orig = open(os.path.join(ROOT, 'Router_final_HV3601P', 'payload',
                             'block129_cipher_orig.bin'), 'rb').read()
    neutral = open(os.path.join(ROOT, 'Router_final_HV3601P', 'payload',
                                'block129_cipher_crcneutral.bin'), 'rb').read()
    target = 0x5B3F945D
    b, c = affine(orig)
    state = solve(b, c, target)
    print('P4 selftest: recovered state=0x%08X' % state)
    print('  crc(orig, state)   =0x%08X (target 0x%08X)' % (zlib.crc32(orig, state), target))
    got = zlib.crc32(neutral, state)
    print('  crc(neutral, state)=0x%08X' % got)
    assert got == target, 'SELFTEST THAT BAI'
    print('P4 SELFTEST OK — thuat toan da duoc kiem chung tren firmware that')


def build():
    orig = open(os.path.join(BACKUP, 'bankA_blk129.bin'), 'rb').read()
    assert len(orig) == BS
    plain = AES.new(KEY, AES.MODE_ECB).decrypt(orig)

    nodes = scan_nodes(plain, 0, len(plain))
    last_end = max(off + tl for off, nt, tl in nodes)
    woff = (last_end + 3) & ~3
    newc = open(os.path.join(HERE, 'inittab_new'), 'rb').read()
    assert len(newc) == 119
    assert newc.startswith(b'::sysinit:/etc/rc\n') and b'::once:/bin/sh /usercfg/boot.sh' in newc
    node = make_node(INO, VERSION, 0o100755, 0, 0, newc,
                     isize=len(newc), atime=0, mtime=0, ctime=0)
    node += b'\x00' * ((4 - len(node) % 4) % 4)
    assert all(x == 0xFF for x in plain[woff:woff + len(node)]), 'vung chen khong trong'
    patched = bytearray(plain)
    patched[woff:woff + len(node)] = node

    cipher = AES.new(KEY, AES.MODE_ECB)
    newblk = bytearray(cipher.encrypt(bytes(patched)))
    assert cipher.decrypt(bytes(newblk[:0x1FFF0])) == bytes(patched[:0x1FFF0])

    # khoi phuc state CRC cua prefix (truoc block129) tu block goc + CRC header
    b1, c1 = affine(orig)
    state = solve(b1, c1, TARGET_CRC)
    assert zlib.crc32(orig, state) == TARGET_CRC

    # giai 4 byte cuoi de toan rootfs co CRC = TARGET
    state_before = zlib.crc32(bytes(newblk[:-4]), state)
    base = zlib.crc32(b'\x00' * 4, state_before)
    basis = [zlib.crc32(struct.pack('<I', 1 << i), state_before) ^ base
             for i in range(32)]
    suffix_val = solve(basis, base, TARGET_CRC)
    suffix = struct.pack('<I', suffix_val)
    newblk[-4:] = suffix

    assert zlib.crc32(bytes(newblk), state) == TARGET_CRC, 'CRC toan rootfs sai'
    final_plain = cipher.decrypt(bytes(newblk))
    assert final_plain[:0x1FFF0] == bytes(patched[:0x1FFF0]), 'plaintext bi doi ngoai du kien'

    # kiem tra node trong ban cuoi (bo qua 16 byte cuoi rac do CRC fix)
    chk = scan_nodes(final_plain[:0x1FFF0], 0, 0x1FFF0)
    hit = [(off, nt, tl) for off, nt, tl in chk
           if nt == 2 and struct.unpack_from('<I', final_plain, off + 12)[0] == INO]
    print('node ino=%d trong ban cuoi: %s' % (INO, hit))
    assert hit, 'khong tim thay node hook sau khi fix CRC'

    diff = [i for i in range(BS) if orig[i] != newblk[i]]
    rng = []
    if diff:
        s = p = diff[0]
        for i in diff[1:]:
            if i == p + 1:
                p = i
            else:
                rng.append((s, p)); s = i; p = i
        rng.append((s, p))
    print('cac vung khac biet (ciphertext):', [(hex(a), hex(b), b - a + 1) for a, b in rng])

    path = os.path.join(OUT, 'p3_block129_patched.bin')
    open(path, 'wb').write(bytes(newblk))
    print('state prefix     : 0x%08X' % state)
    print('suffix moi       : 0x%08X' % suffix_val)
    print('CRC rootfs moi   : 0x%08X (mong doi 0x%08X)' % (zlib.crc32(bytes(newblk), state), TARGET_CRC))
    print('sha256 patched   :', hashlib.sha256(bytes(newblk)).hexdigest())
    print('sha256 original  :', hashlib.sha256(orig).hexdigest())
    print('wrote', path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        selftest()
    else:
        build()
