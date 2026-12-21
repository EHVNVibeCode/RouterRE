#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Do gateway upstream qua ARP tren br0 (apcli0 dang bridge)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402
import time  # noqa: E402

CMD = (
    'for g in 192.168.1.1 192.168.0.1 192.168.3.1 192.168.4.1 192.168.5.1 '
    '192.168.10.1 192.168.100.1 192.168.1.254 192.168.0.254 10.0.0.1 '
    '172.16.0.1 192.168.20.1 192.168.31.1 192.168.88.1 192.168.2.254; do '
    'm=$(arping -c 1 -w 1 -I br0 $g 2>/dev/null | sed -n '
    "'s/.*\\[\\([0-9A-Fa-f:]*\\)\\].*/\\1/p' | sed -n 1p); "
    '[ -n "$m" ] && echo "GATEWAY $g $m"; done; echo SCANDONE'
)


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        t.send(CMD + '\n')
        data = b''
        start = time.time()
        while time.time() - start < 30:
            chunk = t.read(timeout=1.0)
            if chunk:
                data += chunk
        print(data.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
