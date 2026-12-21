#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keo file tu router ve PC qua telnet hexdump (khong can TCP khac)."""
import os
import re
import sys
import time
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out', 'fetched')


def fetch(remote, local, host='192.168.22.253', user='admin', pw='admin'):
    os.makedirs(OUT, exist_ok=True)
    t = login(host, user, pw)
    try:
        t.send("hexdump -v -e '16/1 \"%%02x\" \"\\n\"' %s; echo __DONE__\n" % remote)
        data = b''
        start = time.time()
        last = start
        while time.time() - start < 900:
            chunk = t.read(timeout=1.5)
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
        p = os.path.join(OUT, local)
        open(p, 'wb').write(raw)
        print('%-50s %8d bytes  sha256=%s' %
              (remote, len(raw), hashlib.sha256(raw).hexdigest()))
        print('  ->', p)
        return raw
    finally:
        t.close()


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('usage: fetch_router_file.py <remote_path> <local_name> '
              '[host user pw]')
        raise SystemExit(1)
    fetch(sys.argv[1], sys.argv[2],
          *(sys.argv[3:6] if len(sys.argv) >= 6 else ('192.168.22.253', 'admin', 'admin')))
