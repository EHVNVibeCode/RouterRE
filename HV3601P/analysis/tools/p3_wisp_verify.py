#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem chung WISP: route, NAT, DNS, ping upstream/internet."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login, run  # noqa: E402

CMDS = [
    'kill -HUP $(pgrep dnsmasq) 2>/dev/null; echo HUPOK',
    'cat /var/tmp/default_resolv_proxy.conf',
    'ip route',
    'iptables -t nat -S POSTROUTING | grep MASQUERADE',
    'ping -c 3 -T 3 192.168.1.1',
    'ping -c 3 -T 3 8.8.8.8',
    'ping -c 2 -T 3 google.com',
]


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        for c in CMDS:
            print('=== %s ===' % c)
            print(run(t, c).decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
