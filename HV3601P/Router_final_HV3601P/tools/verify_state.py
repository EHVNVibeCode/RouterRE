#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_state.py — kiểm tra nhanh trạng thái hook trên router."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='192.168.22.253')
    ap.add_argument('--user', default='admin')
    ap.add_argument('--pw', default='admin')
    ap.add_argument('--port', type=int, default=23)
    args = ap.parse_args()

    t = login(args.host, args.user, args.pw, args.port)
    try:
        cmds = [
            'cat /proc/cmdline',
            'cat /proc/zte/verinfo/versionstates',
            'cat /etc/inittab',
            'ls -l /usercfg/boot.sh /usercfg/boot.log 2>&1',
            'find /usercfg/features -maxdepth 2 -type f 2>/dev/null',
            'cat /usercfg/repeater.conf 2>&1; cat /usercfg/sync.conf 2>&1',
            'grep other /proc/mtd; mount | grep other; df -k /mnt/other',
            'mount | grep usercfg',
            'pgrep -f watchdog.sh; ip -4 addr show br0; ip route',
            'echo ---BLOG---; cat /usercfg/boot.log 2>&1',
            'cat /proc/uptime',
        ]
        for c in cmds:
            print('\n=== %s ===' % c)
            print(txt(run_m(t, c, 240)))
    finally:
        t.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
