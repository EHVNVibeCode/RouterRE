#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc file globalenv_register.lua goc cua P3 tu router ve PC."""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out', 'p3_backup')
PATH = '/var/tmp/globalenv_orig.lua'


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        t.send("hexdump -v -e '16/1 \"%%02x\" \"\\n\"' %s; echo __DONE__\n" % PATH)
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
            if time.time() - last > 20:
                break
        s = data.decode('latin1', 'replace')
        i = s.rfind('__DONE__')
        if i >= 0:
            s = s[:i]
        hx = ''.join(l.strip() for l in s.split('\n')
                     if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
        raw = bytes.fromhex(hx)
        print('got %d bytes in %.0fs' % (len(raw), time.time() - start))
        if len(raw) < 13000:
            raise SystemExit('doc that bai')
        import hashlib
        print('sha256', hashlib.sha256(raw).hexdigest())
        open(os.path.join(OUT, 'globalenv_register_p3_orig.lua'), 'wb').write(raw)
        print('wrote', os.path.join(OUT, 'globalenv_register_p3_orig.lua'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
