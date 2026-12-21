#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem tra module/kernel object va script load module tren router."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402


def run(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else '192.168.22.253'
    t = login(host, 'admin', 'admin', 23)
    try:
        cmds = [
            'cat /proc/modules',
            'ls -l /lib/modules 2>&1',
            'find /lib/modules / -maxdepth 4 -name "*.ko" 2>/dev/null',
            'grep -r "insmod\\|modprobe" /etc /usercfg /defcfg 2>/dev/null | head -40',
            'ls -l /etc/init.d 2>&1',
            'cat /proc/devices',
            'ls /sys/class/mtd/mtd0/ 2>&1',
            'cat /proc/mtd',
        ]
        for c in cmds:
            print('\n=== %s ===' % c)
            print(txt(run(t, c, 300)))
    finally:
        t.close()


if __name__ == '__main__':
    main()
