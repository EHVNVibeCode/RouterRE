#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tham khao file globalenv_register.lua goc cua P3 (tam thao bind mount)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

MNT = '/home/httpd/webmodules/config/globalenv_register.lua'
CMDS = [
    'umount ' + MNT,
    'cp ' + MNT + ' /var/tmp/globalenv_orig.lua; ls -l /var/tmp/globalenv_orig.lua /var/lua_session/globalenv_register.lua /usercfg/features/20_workmode/globalenv_register_patched.lua',
    'cmp -s /var/tmp/globalenv_orig.lua /usercfg/features/20_workmode/globalenv_register_patched.lua; echo SAME=$?',
    'mount -o bind /var/lua_session/globalenv_register.lua ' + MNT + '; echo BIND=$?',
    'mount | grep globalenv_register',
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
