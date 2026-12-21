#!/usr/bin/env python3
"""Build a ranged dump ELF: make_seg_elf.py OUT HOST PORT START LENGTH"""
import sys
from make_dump_elf import build

out, host, port, start, length = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4], 0), int(sys.argv[5], 0)
blob = build(host, port, 'main', start=start, length=length)
open(out, 'wb').write(blob)
print('wrote %s: host=%s:%d start=%#x len=%#x (%d bytes ELF)' % (out, host, port, start, length, len(blob)))
