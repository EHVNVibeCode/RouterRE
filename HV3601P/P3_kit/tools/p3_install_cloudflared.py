#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tai cloudflared 2026.12.2 (UPX) len /mnt/other qua HTTP va kiem tra."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

CMDS = [
    'rm -f /mnt/other/cloudflared.upx /mnt/other/cloudflared-ctl.sh',
    'wget -O /mnt/other/cloudflared.upx http://192.168.22.1:18080/cloudflared.upx',
    'ls -l /mnt/other/cloudflared.upx',
    'wget -O /mnt/other/cloudflared-ctl.sh http://192.168.22.1:18080/cloudflared-ctl.sh && chmod 755 /mnt/other/cloudflared-ctl.sh',
    'chmod 755 /mnt/other/cloudflared.upx && /mnt/other/cloudflared.upx --version',
    'df -k /mnt/other',
]


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        for c in CMDS:
            t.send(c + "; echo __M''K__\n")
            r = t.read_until([b'__MK__'], idle=0.8, total=300)
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
