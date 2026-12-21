#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump cac symbol lien quan mtd/nand/spifc/part tu /proc/kallsyms."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'final', 'tools'))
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
    out = []
    try:
        cmds = [
            "cat /proc/kallsyms | grep -Ei 'mtd|nand|spifc|part|flash' | grep -v '\\[.*\\]'",
        ]
        for c in cmds:
            out.append(txt(run(t, c, 600)))
    finally:
        t.close()
    print('\n'.join(out))


if __name__ == '__main__':
    main()
