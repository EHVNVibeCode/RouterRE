#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thay Lua P4 bang Lua da vá dung cho P3 va ap lai bind mount + restart httpd."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

MNT = '/home/httpd/webmodules/config/globalenv_register.lua'
DST = '/var/lua_session/globalenv_register.lua'
SRC = '/usercfg/features/20_workmode/globalenv_register_patched.lua'
CMDS = [
    'wget -O ' + SRC + ' http://192.168.22.1:18080/globalenv_register_p3_patched.lua',
    'chmod 644 ' + SRC + '; ls -l ' + SRC,
    'cp ' + SRC + ' ' + DST + '; chmod 755 ' + DST,
    'umount ' + MNT + ' 2>/dev/null; mount -o bind ' + DST + ' ' + MNT + '; echo BIND=$?',
    'ls -l ' + MNT + '; cmp -s ' + MNT + ' ' + SRC + '; echo SAME=$?',
    'kill $(pgrep httpd); sleep 1; cd /; setsid /bin/httpd </dev/null >/dev/null 2>&1 &',
    'ps | grep httpd',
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
