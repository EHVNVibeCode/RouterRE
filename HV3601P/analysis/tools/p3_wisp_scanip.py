#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tim IP con trong 192.168.1.0/24 de gan cho apcli0 (WAN)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

LO, HI = 180, 254


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        cmd = ('for i in $(seq %d %d); do m=$(arping -c 1 -w 1 -I br0 '
               '192.168.1.$i 2>/dev/null | sed -n '
               "'s/.*\\[\\([0-9A-Fa-f:]*\\)\\].*/\\1/p' | sed -n 1p); "
               '[ -n "$m" ] && echo "USED 192.168.1.$i $m"; done; echo SCANDONE') % (LO, HI)
        t.send(cmd + '\n')
        data = b''
        start = time.time()
        while time.time() - start < 130:
            chunk = t.read(timeout=1.0)
            if chunk:
                data += chunk
            if b'SCANDONE' in data and time.time() - start > 5:
                break
        txt = data.decode('latin1', 'replace')
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith('USED ') or s == 'SCANDONE':
                print(s)
        used = {int(l.split()[1].rsplit('.', 1)[1])
                for l in txt.splitlines() if l.strip().startswith('USED ')}
        free = [i for i in range(LO, HI + 1) if i not in used]
        print('FREE_FIRST=', ['192.168.1.%d' % i for i in free[:15]])
    finally:
        t.close()


if __name__ == '__main__':
    main()
