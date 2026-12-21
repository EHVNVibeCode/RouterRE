#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc file config da luu tu router ve PC de kiem chung (hexdump qua telnet)."""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

PATH = sys.argv[1] if len(sys.argv) > 1 else '/usercfg/db_user_cfg.xml'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
    os.path.dirname(HERE), 'out', 'fetched', 'db_user_cfg_now.bin')


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        t.send('hexdump -v -e \'16/1 "%%02x" "\\n"\' %s; echo __DONE__\n' % PATH)
        data = b''
        start = time.time()
        last = start
        while time.time() - start < 600:
            chunk = t.read(timeout=1.5)
            if chunk:
                data += chunk
                last = time.time()
            if b'__DONE__' in data.lower():
                break
            if time.time() - last > 25:
                break
        s = data.decode('latin1', 'replace')
        i = s.rfind('__DONE__')
        if i >= 0:
            s = s[:i]
        hx = ''.join(l.strip() for l in s.split('\n')
                     if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
        raw = bytes.fromhex(hx)
        print('PATH=%s got %d bytes in %.0fs' % (PATH, len(raw), time.time() - start))
        if len(raw) < 1000:
            raise SystemExit('doc that bai')
        with open(OUT, 'wb') as f:
            f.write(raw)
        print('wrote', OUT)
    finally:
        t.close()


if __name__ == '__main__':
    main()
