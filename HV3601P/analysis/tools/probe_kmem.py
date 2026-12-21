#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_kmem.py - doc thu kernel text qua /dev/kmem hoac /dev/mem."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login
from probe_addpart import run_m, txt, read_bytes, push_batched
from make_memread import build as build_memread

HOST = '192.168.22.253'
LOG = os.path.join(os.path.dirname(HERE), 'notes', 'memread_probe.txt')
buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_one(t, src, addr, length, dst, label):
    log('\n=== %s: %s @ 0x%X len=%d -> %s ===' % (label, src, addr, length, dst))
    elf = build_memread(src, addr, length, dst)
    remote = '/tmp/mr_%s' % label
    push_batched(t, elf, remote)
    back = read_bytes(t, remote, 0, len(elf))
    log('pullback match=%s' % (back == elf))
    out = txt(run_m(t, 'rm -f %s; chmod 755 %s; sync; %s; echo RET=$?; sync; '
                      'ls -l %s 2>&1; hexdump -C -n %d %s 2>&1'
                      % (dst, remote, remote, dst, length, dst), 600))
    log(out)


def main():
    t = login(HOST, 'admin', 'admin')
    try:
        run_one(t, '/dev/kmem', 0xC0225B94, 256, '/tmp/func.bin', 'kmem')
        run_one(t, '/dev/mem', 0x80225B94, 256, '/tmp/func2.bin', 'mem_phys')
        run_one(t, '/dev/mem', 0xC0225B94, 256, '/tmp/func3.bin', 'mem_virt')
    finally:
        t.close()
    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    log('WROTE ' + LOG)


if __name__ == '__main__':
    main()
