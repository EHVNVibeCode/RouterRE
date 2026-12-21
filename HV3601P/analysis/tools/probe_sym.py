#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tra cuu ten symbol theo dia chi trong /proc/kallsyms."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402


def main():
    addrs = sys.argv[1:]
    if not addrs:
        print('usage: probe_sym.py c0046e38 ...')
        return 1
    pat = '^(' + '|'.join(addrs) + ') '
    cmd = "cat /proc/kallsyms | grep -E '%s'" % pat
    t = login('192.168.22.253', 'admin', 'admin', 23)
    try:
        t.send(cmd + "; echo __M''K__\n")
        r = t.read_until([b'__MK__'], idle=1.0, total=300)
        s = r.decode('latin1', 'replace')
        print(s[:s.rfind('__MK__')] if '__MK__' in s else s)
    finally:
        t.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
