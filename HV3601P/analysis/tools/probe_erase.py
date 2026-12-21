#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_erase.py -- thu MEMERASE tren cac thiet bi/offset khac nhau."""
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


def do_erase(t, name, dev, off, ln=0x20000):
    elf, _ = build(b'', off, dev, do_erase=True, erase_len=ln, do_write=False)
    remote = '/tmp/e_%s' % name
    push(t, elf, remote)
    r = txt(run_m(t, "chmod 755 %s; %s; echo ERET=$?" % (remote, remote)))
    m = re.search(r'ERET=(-?\d+)', r)
    return int(m.group(1)) if m else None


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        for c in ['cat /sys/class/mtd/mtd6/name /sys/class/mtd/mtd6/size /sys/class/mtd/mtd6/erasesize /sys/class/mtd/mtd6/flags /sys/class/mtd/mtd6/type 2>&1',
                  'ls -l /dev/mtd6 /dev/mtd7 /dev/mtd11',
                  'hexdump -s $((0x%x)) -n 32 /dev/mtd0' % (0x700000 + 0x35E000)]:
            print('=== ' + c)
            print(txt(run_m(t, c, 120)))
        print('== erase mtd11 last block ==')
        print('   ret =', do_erase(t, 'm11', '/dev/mtd11', 0x1E0000))
        print('== erase mtd0 @0x4B40000 (unused, FF) ==')
        print('   ret =', do_erase(t, 'm0', '/dev/mtd0', 0x4B40000))
        print('== erase mtd6 last block again ==')
        print('   ret =', do_erase(t, 'm6', '/dev/mtd6', 0x35E000))
    finally:
        t.close()


if __name__ == '__main__':
    main()
