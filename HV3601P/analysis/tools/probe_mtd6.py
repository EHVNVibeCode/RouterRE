#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_mtd6.py -- kiem tra /dev/mtd6 co trong suot (plaintext) khong, va
test ghi 64 byte vao block cuoi cua phan vung kernel1.

Khong dung toi du lieu kernel dang dung (chi block cuoi, vung 0xFF).
"""
import os
import re
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\final\tools')
from tnclient import login                      # noqa: E402
from make_mtd_writer import build               # noqa: E402
from Crypto.Cipher import AES                   # noqa: E402

HOST = '192.168.22.253'
KEY = b'HV3601P9ad923b86'
KBASE = 0x700000
KPART = 0x360000
TEST_BLK = 0x35E000
TEST_OFF = 0x35E100
TEST_LEN = 64


def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def parse_hex(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''


def rd(t, dev, off, n, total=600):
    return parse_hex(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                           % (off, n, dev), total=total))


def push(t, data, remote, chunk=400, batch=8, total=180):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    for b in range(0, len(pieces), batch):
        lines = []
        for j, p in enumerate(pieces[b:b + batch]):
            idx = b + j
            esc = ''.join('\\%03o' % x for x in p)
            redir = '>' if idx == 0 else '>>'
            lines.append("printf '" + esc + "' " + redir + " " + remote)
        mk = '__B%d__' % b
        lines.append("echo __B''%d__" % b)
        t.send('\n'.join(lines) + '\n')
        r = t.read_until([mk.encode()], idle=0.8, total=total)
        if mk.encode() not in r:
            raise RuntimeError('push batch that bai')


def main():
    plain = open(r'Z:\VMShare\Router\analysis\out\kernel1_patched_plain.bin', 'rb').read()
    cipher = open(r'Z:\VMShare\Router\analysis\out\kernel1_patched_cipher.bin', 'rb').read()
    dump = open(r'Z:\VMShare\Router\dumps_programmer\new_dump.bin', 'rb').read(KBASE + KPART)
    raw_orig = dump[KBASE:KBASE + KPART]

    t = login(HOST, 'admin', 'admin')
    ok = True
    try:
        print('== 1. doc /dev/mtd6 offset 0 ==')
        m6 = rd(t, '/dev/mtd6', 0, 0x40)
        print('   mtd6 :', m6.hex(' '))
        print('   plain:', plain[:0x40].hex(' '))
        print('   raw  :', raw_orig[:0x40].hex(' '))
        transparent_read = (m6 == plain[:0x40])
        print('   => mtd6 tra PLAINTEXT' if transparent_read else '   => mtd6 tra RAW/CIPHER')

        print('== 2. doc /dev/mtd0 @0x%X ==' % KBASE)
        m0 = rd(t, '/dev/mtd0', KBASE, 0x40)
        print('   mtd0 :', m0.hex(' '))
        print('   dump :', raw_orig[:0x40].hex(' '))
        print('   => khop dump:', m0 == raw_orig[:0x40])
        if m0 != raw_orig[:0x40]:
            ok = False

        print('== 3. version header hien tai (mtd0 @0x1AA0000) ==')
        h = rd(t, '/dev/mtd0', 0x1AA0000, 0x200, total=600)
        hd = dump[0x1AA0000:0x1AA0000 + 0x200]
        print('   len=%d khop dump=%s selfcrc=%s' %
              (len(h), h == hd,
               zlib.crc32(h[:0x1fc]) & 0xffffffff == struct.unpack_from('<I', h, 0x1fc)[0] if len(h) == 0x200 else '?'))
        if h != hd:
            ok = False

        print('== 4. TEST GHI: erase block 0x%X cua mtd6 ==' % TEST_BLK)
        elf, _ = build(b'', TEST_BLK, '/dev/mtd6', do_erase=True, erase_len=0x20000, do_write=False)
        push(t, elf, '/tmp/m6erase')
        r = txt(run_m(t, "chmod 755 /tmp/m6erase; /tmp/m6erase; echo ERET=$?"))
        print('   ', r.strip().replace('\n', ' '))

        payload = bytes([0xA5]) * TEST_LEN
        print('== 5. TEST GHI: 64 byte 0xA5 tai mtd6 offset 0x%X ==' % TEST_OFF)
        elf2, _ = build(payload, TEST_OFF, '/dev/mtd6', do_erase=False, do_write=True)
        push(t, elf2, '/tmp/m6write')
        r = txt(run_m(t, "chmod 755 /tmp/m6write; /tmp/m6write; echo WRET=$?"))
        print('   ', r.strip().replace('\n', ' '))

        back6 = rd(t, '/dev/mtd6', TEST_OFF, TEST_LEN)
        back0 = rd(t, '/dev/mtd0', KBASE + TEST_OFF, TEST_LEN)
        aes_a5 = AES.new(KEY, AES.MODE_ECB).encrypt(payload)
        print('   mtd6 readback:', back6.hex(' '))
        print('   mtd0 readback:', back0.hex(' '))
        print('   AES(0xA5*64) :', aes_a5.hex(' '))
        if back6 == payload:
            print('   => WRITE qua mtd6 duoc MA HOA TRONG SUOT (ghi plaintext)')
        elif back6 == aes_a5:
            print('   => WRITE qua mtd6 KHONG ma hoa (ghi thang)')
        else:
            print('   => KHONG XAC DINH (readback la)')
            ok = False
        if back0 == aes_a5:
            print('   => RAW flash = AES(plaintext) -- dung key/ECB nhu local')
        elif back0 == payload:
            print('   => RAW flash = plaintext')
        else:
            print('   => RAW flash KHONG khop gia thuyet')
            ok = False
    finally:
        t.close()
    print('\n== KET LUAN: %s ==' % ('OK' if ok else 'CO VAN DE'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
