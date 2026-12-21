#!/usr/bin/env python3
"""run.py - run one or more shell commands on the router over telnet.

usage:
  python run.py <host> <cmd> [cmd ...]
  python run.py 192.168.2.200 "/tmp/hello a b" "uname -a"
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tnclient import login  # noqa: E402


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    host, cmds = sys.argv[1], sys.argv[2:]
    t = login(host, 'admin', 'admin')
    t.read_until([b'# '], idle=0.8, total=10)
    rc = 0
    for i, cmd in enumerate(cmds):
        mark = 'ZRUN%dZ' % i
        t.send(cmd + '; echo "RC=$? ZRU""N%dZ"\n' % i)
        buf = b''
        start = time.time()
        while time.time() - start < 120:
            c = t.read(0.35)
            if c:
                buf += c
                if mark.encode() in buf:
                    break
        text = buf.decode('latin1', 'replace')
        body, _, _tail = text.partition(mark)
        # drop the echoed command line (the pty prints it back)
        lines = body.splitlines()
        if lines and cmd[:40] in lines[0]:
            lines = lines[1:]
        body = '\n'.join(lines)
        print('=== %s ===' % cmd)
        print(body.strip('\r\n'))
        m = re.search(r'RC=(\d+)', body)
        if not m or m.group(1) != '0':
            rc = 1
            print('  (exit %s)' % (m.group(1) if m else '?'))
    t.close()
    return rc


if __name__ == '__main__':
    sys.exit(main())

