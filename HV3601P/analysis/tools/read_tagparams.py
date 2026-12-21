#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc 512 byte dau cua /dev/mtd2 tren router va parse TagParams."""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402


def read_hex(t, cmd, want_bytes=512, total=60):
    t.send(cmd + '\n')
    data = b''
    start = time.time()
    last = start
    while time.time() - start < total:
        chunk = t.read(timeout=0.8)
        if chunk:
            data += chunk
            last = time.time()
        s = data.decode('latin1', 'replace')
        hx = ''.join(l.strip() for l in s.split('\n')
                     if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
        if len(hx) // 2 >= want_bytes:
            return bytes.fromhex(hx[:want_bytes * 2])
        if time.time() - last > 10:
            break
    return b''


def parse(d):
    print('tag bytes', len(d))
    i = 0
    out = {}
    while i + 16 <= len(d):
        if d[i:i + 4] == b'\x02\x00\x00\x00':
            tid = int.from_bytes(d[i + 4:i + 8], 'little')
            val_start = i + 16
            j = d.find(b'\x02\x00\x00\x00', val_start)
            if j < 0:
                j = len(d)
            val = d[val_start:j]
            print('off=0x%03X id=%5d (0x%04X) len=%3d val=%r'
                  % (i, tid, tid, len(val), val[:64]))
            out.setdefault(tid, []).append(val)
            i = j
        else:
            i += 1
    return out


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        d = read_hex(t, 'hexdump -v -e \'16/1 "%02x" "\\n"\' /dev/mtd2',
                     want_bytes=1024)
        p = os.path.join(os.path.dirname(HERE), 'out', 'fetched',
                         'mtd2_tag_head.bin')
        open(p, 'wb').write(d)
        print('wrote', p)
        out = parse(d)
        print()
        for tid in (6, 12, 15, 32, 256):
            if tid in out:
                print('id', tid, '->', [v[:64] for v in out[tid]])
    finally:
        t.close()


if __name__ == '__main__':
    main()
