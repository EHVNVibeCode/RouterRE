#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_write.py -- erase block cuoi kernel1 qua /dev/mtd0, roi test ghi
qua /dev/mtd6 (partition-relative) de xac dinh co passthrough khong.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\final\tools')
from tnclient import login                      # noqa: E402
from make_mtd_writer import build               # noqa: E402


def run_m(t, cmd, total=300):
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
            raise RuntimeError('push that bai')


def run_elf(t, tag, payload, dev, off, erase=False, elen=0x20000):
    elf, _ = build(payload, off, dev, do_erase=erase, erase_len=elen, do_write=bool(payload))
    remote = '/tmp/pw_%s' % tag
    push(t, elf, remote)
    r = txt(run_m(t, "chmod 755 %s; %s; echo RRET=$?" % (remote, remote)))
    m = re.search(r'RRET=(-?\d+)', r)
    return int(m.group(1)) if m else None


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    KB = 0x700000
    BLK = 0x340000
    try:
        print('== truoc: mtd6@0x%X, mtd0@0x%X ==' % (BLK, KB + BLK))
        print('  mtd6:', rd(t, '/dev/mtd6', BLK, 32).hex(' '))
        print('  mtd0:', rd(t, '/dev/mtd0', KB + BLK, 32).hex(' '))

        print('== erase qua mtd0 @0x%X len 0x20000 ==' % (KB + BLK))
        print('  ret =', run_elf(t, 'er0', b'', '/dev/mtd0', KB + BLK, erase=True))

        print('== sau erase ==')
        print('  mtd6:', rd(t, '/dev/mtd6', BLK, 32).hex(' '))
        print('  mtd0:', rd(t, '/dev/mtd0', KB + BLK, 32).hex(' '))

        print('== ghi 64x0xA5 qua mtd6 offset 0x%X ==' % (BLK + 0x100))
        print('  ret =', run_elf(t, 'wr6', bytes([0xA5]) * 64, '/dev/mtd6', BLK + 0x100))

        b6 = rd(t, '/dev/mtd6', BLK + 0x100, 64)
        b0 = rd(t, '/dev/mtd0', KB + BLK + 0x100, 64)
        print('  mtd6:', b6.hex(' '))
        print('  mtd0:', b0.hex(' '))
        if b6 == bytes([0xA5]) * 64:
            print('  => mtd6 write PASSTHROUGH (raw)')
        else:
            print('  => mtd6 write KHONG passthrough / loi')
        print('== ket thuc: block cuoi kernel1 hien tai ==')
        print('  mtd6 first32:', rd(t, '/dev/mtd6', BLK, 32).hex(' '))
    finally:
        t.close()


if __name__ == '__main__':
    main()
