#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thu /proc/tm/shell + bat /proc/kmsg de xem ket qua."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tnclient import login  # noqa: E402


def run(t, cmd, total=180):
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
            "rm -f /tmp/kmsg; cat /proc/kmsg > /tmp/kmsg 2>&1 & KPID=$!; sleep 1; "
            "echo 'jiffies' > /proc/tm/shell; echo '-a jiffies' > /proc/tm/shell; "
            "echo '-s c000c4e0' > /proc/tm/shell; "
            "echo 'pt_info' > /proc/tm/shell; "
            "echo '-a pt_info' > /proc/tm/shell; "
            "echo 'ptPartition_info' > /proc/tm/shell; "
            "echo 'bootPara' > /proc/tm/shell; "
            "echo 'isOpenFW' > /proc/tm/shell; "
            "echo 'zte_token' > /proc/tm/shell; "
            "sleep 2; kill $KPID 2>/dev/null; echo ---KMSG---; cat /tmp/kmsg",
        ]
        for c in cmds:
            print(txt(run(t, c, 180)))
    finally:
        t.close()


if __name__ == '__main__':
    main()
