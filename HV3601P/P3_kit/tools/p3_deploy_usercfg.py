#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tai usercfg.tar.gz qua TFTP va giai nen vao /usercfg tren router."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    cmds = [
        'rm -f /var/tmp/usercfg.tar.gz',
        'cd /var/tmp && tftp -g -r usercfg.tar.gz 192.168.22.1 && ls -l usercfg.tar.gz',
        'tar -xzf /var/tmp/usercfg.tar.gz -C /usercfg && echo TAR_OK',
        'chmod 755 /usercfg/boot.sh',
        'for f in /usercfg/features/*/apply.sh; do chmod 755 "$f"; done',
        'find /usercfg -type f',
        'ls -l /usercfg/boot.sh /usercfg/features/80_cloudflared/apply.sh',
    ]
    try:
        for c in cmds:
            t.send(c + '; echo __C__\n')
            time.sleep(0.3)
            r = t.read_until([b'__C__'], idle=0.8, total=120)
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
