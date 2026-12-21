#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""try_addpart.py - thu cac bien the BLKPG ADD cho den khi tao duoc partition."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login
from make_addpart import build as build_addpart

HOST = '192.168.22.253'
LOG = os.path.join(os.path.dirname(HERE), 'notes', 'addpart_try.txt')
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
            raise RuntimeError('push batch that bai')
        log('    push batch %d/%d' % (b // batch + 1, nb))


def run_addpart(t, start, length, datalen):
    elf = build_addpart(start, length, 'data', datalen=datalen)
    remote = '/tmp/addpart_try'
    push_batched(t, elf, remote)
    back = read_bytes(t, remote, 0, len(elf))
    if back != elf:
        raise SystemExit('PULLBACK MISMATCH')
    out = txt(run_m(t, 'chmod 755 %s; sync; %s; echo RET=$?; sync' % (remote, remote), 600))
    log('  exec: ' + out.strip().replace('\n', ' | '))
    m = re.search(r'RET=(\d+)', out)
    ret = int(m.group(1)) if m else None
    return ret


def find_data(t):
    s = txt(run_m(t, 'cat /proc/mtd'))
    for line in s.split('\n'):
        if '"data"' in line:
            return line.strip()
    return None


def main():
    log('== TRY ADDPART ==')
    t = login(HOST, 'admin', 'admin')
    try:
        variants = [
            (0x4B00000, 0x3400000, 152),
            (0x4B00000, 0x3400000, 148),
            (0x4B00000, 0x2000000, 152),
            (0x4B00000, 0x200000, 152),
            (0x4B00000, 0x200000, 148),
        ]
        for start, length, dl in variants:
            log('\n--- start=0x%X len=0x%X datalen=%d ---' % (start, length, dl))
            ret = run_addpart(t, start, length, dl)
            log('  ret=%s' % ret)
            line = find_data(t)
            if line:
                log('  TAO THANH CONG: ' + line)
                log(txt(run_m(t, 'cat /proc/mtd; echo ---; '
                                'ls -l /dev/mtd12 /dev/mtdblock12 2>&1')))
                break
            log('  chua thay partition "data"')
        else:
            log('\nKHONG BIEN THE NAO THANH CONG')
    finally:
        t.close()

    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    log('WROTE ' + LOG)


if __name__ == '__main__':
    main()
