#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sao luu cac vung flash se can de restore truoc khi vá P3.

Chi doc (/dev/mtd0), khong ghi. Luu vao analysis/out/p3_backup/.
"""
import hashlib
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out', 'p3_backup')
HOST = os.environ.get('ROUTER_HOST', '192.168.22.253')
USER = os.environ.get('ROUTER_USER', 'admin')
PW = os.environ.get('ROUTER_PW', 'admin')

# (ten, offset tuyet doi, kich thuoc) -- chi cac vung lien quan den hook boot
REGIONS = [
    ('bankA_blk129', 0x1A80000, 0x20000),
    ('bankA_header', 0x1AA0000, 0x20000),
    ('bankB_blk129', 0x3880000, 0x20000),
    ('bankB_header', 0x38A0000, 0x20000),
]


def read_region(t, off, n):
    cmd = ("hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' /dev/mtd0"
           % (off, n))
    t.send(cmd + '; echo __DONE__\n')
    data = b''
    start = time.time()
    last = start
    while time.time() - start < 900:
        chunk = t.read(timeout=2.0)
        if chunk:
            data += chunk
            last = time.time()
        if b'__DONE__' in data.lower():
            break
        if time.time() - last > 30:
            break
    s = data.decode('latin1', 'replace')
    i = s.rfind('__DONE__')
    if i >= 0:
        s = s[:i]
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx), time.time() - start


def main():
    os.makedirs(OUT, exist_ok=True)
    t = login(HOST, USER, PW)
    manifest = []
    try:
        for name, off, n in REGIONS:
            raw, dt = read_region(t, off, n)
            if len(raw) != n:
                raise SystemExit('DOC THAT BAI %s: %d/%d byte' % (name, len(raw), n))
            path = os.path.join(OUT, name + '.bin')
            open(path, 'wb').write(raw)
            digest = hashlib.sha256(raw).hexdigest()
            print('%-14s off=0x%08X len=0x%X  %5.0fs  sha256=%s'
                  % (name, off, n, dt, digest), flush=True)
            manifest.append('%s 0x%08X 0x%X %s' % (name, off, n, digest))
        open(os.path.join(OUT, 'MANIFEST.txt'), 'w', encoding='utf-8').write(
            '\n'.join(manifest) + '\n')
        print('DA SAO LUU ->', OUT)
    finally:
        t.close()


if __name__ == '__main__':
    main()
