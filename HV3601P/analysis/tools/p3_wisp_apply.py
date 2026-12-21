#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ap WISP live: apcli0 = WAN (192.168.1.200), br0 = LAN 192.168.2.x + NAT."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login, run  # noqa: E402

WAN = 'apcli0'
BR = 'br0'
WANIP = '192.168.1.200'
GW = '192.168.1.1'
LANNET = '192.168.2.0/24'

CMDS = [
    'brctl delif %s %s; echo DELIF=$?' % (BR, WAN),
    'ip addr flush dev %s; ip addr add %s/24 dev %s; ip link set %s up' % (WAN, WANIP, WAN, WAN),
    'ip route replace default via %s dev %s; echo ROUTE=$?' % (GW, WAN),
    'echo 1 > /proc/sys/net/ipv4/ip_forward',
    'iptables -C FORWARD -s %s -j ACCEPT 2>/dev/null || iptables -I FORWARD 1 -s %s -j ACCEPT' % (LANNET, LANNET),
    'iptables -C FORWARD -d %s -m state --state ESTABLISHED,RELATED -j ACCEPT 2>/dev/null || iptables -I FORWARD 2 -d %s -m state --state ESTABLISHED,RELATED -j ACCEPT' % (LANNET, LANNET),
    'iptables -t nat -C POSTROUTING -s %s -o %s -j MASQUERADE 2>/dev/null || iptables -t nat -I POSTROUTING 1 -s %s -o %s -j MASQUERADE' % (LANNET, WAN, LANNET, WAN),
    "printf 'nameserver %s\\nnameserver 8.8.8.8\\n' > /var/tmp/default_resolv_proxy.conf; cat /var/tmp/default_resolv_proxy.conf",
    'kill -HUP $(pgrep dnsmasq) 2>/dev/null; echo HUP=$?',
    'ip -4 addr show %s; ip route; brctl show %s' % (WAN, BR),
    'ping -c 3 -W 2 %s; echo PINGGW=$?' % GW,
    'ping -c 3 -W 2 8.8.8.8; echo PINGNET=$?',
]


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        for c in CMDS:
            r = run(t, c, '__M__')
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
