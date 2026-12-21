#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_mtd11_patch.py - push + chay thu mtd11_patch.elf tren router dang chay.

Khong ghi flash. Chi ghi /dev/mem (RAM) va remount /mnt/other.
"""
import hashlib
import os
import re
import sys
import time

sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
ELF = r'Z:\VMShare\Router\analysis\out\mtd11_patch.elf'
REMOTE = '/tmp/mtd11_patch.elf'


def run_m(t, cmd, total=120, idle=0.8):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=idle, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def parse_hex(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''


def read_bytes(t, dev, off, n, total=300):
    return parse_hex(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                          % (off, n, dev), total=total))


def push_batched(t, data, remote, chunk=400, batch=8):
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
        r = t.read_until([mk.encode()], idle=0.8, total=240)
        if mk.encode() not in r:
            raise RuntimeError('batch marker missing')


def main():
    t = login(HOST, 'admin', 'admin')
    try:
        elf = open(ELF, 'rb').read()
        print('local elf=%d sha256=%s' % (len(elf), hashlib.sha256(elf).hexdigest()))
        t0 = time.time()
        push_batched(t, elf, REMOTE)
        back = read_bytes(t, REMOTE, 0, len(elf))
        print('pullback=%d match=%s (%.1fs)' % (len(back), back == elf, time.time() - t0))
        if back != elf:
            raise SystemExit('PULLBACK MISMATCH')

        r = run_m(t, "chmod 755 %s; sync; /bin/sh -c '%s; echo RC=$?'" % (REMOTE, REMOTE), total=60)
        print(txt(r).strip())

        r = run_m(t, "grep other /proc/mtd; umount /mnt/other 2>/dev/null; "
                     "mount -t jffs2 /dev/mtdblock11 /mnt/other >/dev/null 2>&1; echo MNT=$?; "
                     "df -k /mnt/other; ls -l /mnt/other; "
                     "cmp /dev/mtdblock6 /mnt/other/kern.bin; echo CMP=$?", total=180)
        print(txt(r).strip())
    finally:
        t.close()


if __name__ == '__main__':
    main()
