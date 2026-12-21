#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_addpart.py - thu tao MTD partition runtime bang BLKPG (chua format)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login
from make_addpart import build as build_addpart

HOST = '192.168.22.253'
LOG = os.path.join(os.path.dirname(HERE), 'notes', 'addpart_probe.txt')
START = 0x4B00000
LENGTH = 0x3500000
NAME = 'data'

buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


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


def read_bytes(t, dev, off, n, total=900):
    return parse_hex(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                           % (off, n, dev), total=total))


def push_batched(t, data, remote, chunk=400, batch=8, total=300):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    nb = (len(pieces) + batch - 1) // batch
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
        r = t.read_until([mk.encode()], idle=0.9, total=total)
        if mk.encode() not in r:
            raise RuntimeError('push batch %d/%d that bai' % (b // batch + 1, nb))
        log('    push batch %d/%d' % (b // batch + 1, nb))


def main():
    log('== PROBE ADDPART ==')
    log('start=0x%X length=0x%X name=%s' % (START, LENGTH, NAME))
    t = login(HOST, 'admin', 'admin')
    try:
        log('--- truoc ---')
        log(txt(run_m(t, 'cat /proc/mtd; echo ---; cat /proc/cmdline')))

        elf = build_addpart(START, LENGTH, NAME)
        log('elf=%d bytes' % len(elf))
        remote = '/tmp/addpart'
        push_batched(t, elf, remote)
        back = read_bytes(t, remote, 0, len(elf))
        log('pullback match=%s' % (back == elf))
        if back != elf:
            raise SystemExit('PULLBACK MISMATCH')
        out = txt(run_m(t, 'chmod 755 %s; sync; %s; echo RET=$?; sync' % (remote, remote), 600))
        log(out)

        log('--- sau ---')
        log(txt(run_m(t, 'cat /proc/mtd')))
        log(txt(run_m(t, 'ls /sys/class/mtd/ | tr "\\n" " "; echo')))
        log(txt(run_m(t, 'for i in 12 13; do echo "-- mtd$i"; '
                        'for f in name size erasesize oobsize type flags bad_blocks; do '
                        'echo "  $f=$(cat /sys/class/mtd/mtd$i/$f 2>&1)"; done; done')))
        log(txt(run_m(t, 'ls -l /dev/mtd12 /dev/mtdblock12 2>&1; '
                        'cat /proc/partitions')))
    finally:
        t.close()

    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    log('WROTE ' + LOG)


if __name__ == '__main__':
    main()
