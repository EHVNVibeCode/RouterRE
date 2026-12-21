#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cap nhat 50_wlansync tren router: mac dinh TAT, bo sync.conf."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

CMDS = [
    'wget -O /usercfg/features/50_wlansync/apply.sh http://192.168.22.1:18080/50_wlansync_apply.sh',
    'chmod 755 /usercfg/features/50_wlansync/apply.sh; rm -f /usercfg/sync.conf',
    'sh -n /usercfg/features/50_wlansync/apply.sh; echo SHN=$?',
    'grep -n "mac dinh TAT\\|sync.conf\\|force_off" /usercfg/features/50_wlansync/apply.sh',
    'ls -l /usercfg/features/50_wlansync/apply.sh',
]


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        for c in CMDS:
            t.send(c + "; echo __M''K__\n")
            r = t.read_until([b'__MK__'], idle=0.8, total=120)
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
