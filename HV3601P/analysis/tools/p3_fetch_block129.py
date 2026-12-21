#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc block 129 cua rootfs (bank dang boot) tu router P3 qua telnet."""
import hashlib
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out')
HOST = os.environ.get('ROUTER_HOST', '192.168.22.253')
USER = os.environ.get('ROUTER_USER', 'admin')
PW = os.environ.get('ROUTER_PW', 'admin')
OFF = 0x1A80000  # bank A block129
LEN = 0x20000


def main():
    t = login(HOST, USER, PW)
    try:
        cmd = ("hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' /dev/mtd0"
               % (OFF, LEN))
        t.send(cmd + "; echo __DONE__\n")
        data = b''
        start = time.time()
        last = start
        while time.time() - start < 900:
            chunk = t.read(idle=2.0)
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
        raw = bytes.fromhex(hx)
        print('got %d bytes (expect %d) in %.0fs' % (len(raw), LEN, time.time() - start))
        if len(raw) != LEN:
            raise SystemExit('DO NOT WRITE - short read')
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, 'p3_block129_orig.bin')
        open(path, 'wb').write(raw)
        print('sha256', hashlib.sha256(raw).hexdigest())
        print('wrote', path)
    finally:
        t.close()


if __name__ == '__main__':
    main()
