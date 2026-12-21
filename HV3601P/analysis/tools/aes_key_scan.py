#!/usr/bin/env python3
"""
aes_key_scan.py - Do tim AES key trong mot dump/firmware bang cap
known-plaintext/ciphertext da biet.

Y tuong: mtd8 cua dump moi la AES-ECB (da chung minh: 1 trieu block
plaintext -> ciphertext la anh xa 1:1, khong phu thuoc vi tri).
Neu key nam dau do trong firmware (bootloader, kernel, config...),
ta thu moi cua so 16/32 byte lam key va so khop voi block dau tien.

Dung:
  python aes_key_scan.py <file> [<file> ...] --plain <mtd8_plain> --cipher <dump> --cipher-off 0xA60000
"""
import sys
import struct
import argparse
import time

try:
    from Crypto.Cipher import AES
except ImportError:
    raise SystemExit('can pycryptodome: pip install pycryptodome')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--plain', required=True)
    ap.add_argument('--cipher', required=True)
    ap.add_argument('--cipher-off', default='0xA60000')
    ap.add_argument('--max', default=0, type=int,
                    help='chi quet N byte dau moi file (0 = tat ca)')
    ap.add_argument('--blocks', default=2, type=int,
                    help='so block 16B dung de xac nhan')
    a = ap.parse_args()

    poff = int(a.cipher_off, 0)
    P = open(a.plain, 'rb').read()
    C = open(a.cipher, 'rb').read()
    nblk = a.blocks
    pairs = [(P[i * 16:(i + 1) * 16], C[poff + i * 16:poff + (i + 1) * 16])
             for i in range(nblk)]
    print('pair0: P=%s C=%s' % (pairs[0][0].hex(), pairs[0][1].hex()))

    total = 0
    t0 = time.time()
    hits = []
    for path in a.files:
        data = open(path, 'rb').read()
        if a.max:
            data = data[:a.max]
        n = (len(data) - 16) // 16
        print('scan %-60s %d cua so' % (path, n))
        for i in range(n):
            off = i * 16
            k = data[off:off + 16]
            try:
                c = AES.new(k, AES.MODE_ECB).encrypt(pairs[0][0])
            except Exception:
                continue
            if c == pairs[0][1]:
                ok = all(AES.new(k, AES.MODE_ECB).encrypt(p) == cc
                         for p, cc in pairs[1:])
                print('  *** MATCH AES-128 key=%s @ %s +0x%x %s'
                      % (k.hex(), path, off, 'verified' if ok else 'block0 only'))
                hits.append((path, off, 16, k.hex()))
            if off + 32 <= len(data):
                k2 = data[off:off + 32]
                try:
                    c = AES.new(k2, AES.MODE_ECB).encrypt(pairs[0][0])
                except Exception:
                    continue
                if c == pairs[0][1]:
                    ok = all(AES.new(k2, AES.MODE_ECB).encrypt(p) == cc
                             for p, cc in pairs[1:])
                    print('  *** MATCH AES-256 key=%s @ %s +0x%x %s'
                          % (k2.hex(), path, off, 'verified' if ok else 'block0 only'))
                    hits.append((path, off, 32, k2.hex()))
            total += 1
            if total % 500000 == 0:
                el = time.time() - t0
                print('  ... %d cua so, %.0fs (%.0f/s)' % (total, el, total / el),
                      flush=True)
    print('done: %d cua so, %.1fs, %d hit' % (total, time.time() - t0, len(hits)))
    for h in hits:
        print(h)


if __name__ == '__main__':
    main()
