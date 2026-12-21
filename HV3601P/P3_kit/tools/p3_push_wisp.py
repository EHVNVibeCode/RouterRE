#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Day feature 65_wisp len router qua HTTP va kiem tra cu phap."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login, run  # noqa: E402

FILES = ['common.sh', 'apply.sh', 'watchdog.sh', 'wisp.conf']
DEST = '/usercfg/features/65_wisp'
URL = 'http://192.168.2.1:18080'


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        cmds = ['mkdir -p ' + DEST]
        for f in FILES:
            cmds.append('wget -O %s/%s %s/%s' % (DEST, f, URL, f))
        cmds += [
            'chmod 755 %s/apply.sh %s/common.sh %s/watchdog.sh; chmod 644 %s/wisp.conf' % (DEST, DEST, DEST, DEST),
            'for f in apply.sh common.sh watchdog.sh; do sh -n %s/$f; echo SHN_$f=$?; done' % DEST,
            'ls -l %s' % DEST,
            'grep -n "WANIP\|GW=\|LANNET\|DNS" %s/wisp.conf' % DEST,
            'ls -l /usercfg/features/60_repeater_bridge/ | grep apply',
        ]
        for c in cmds:
            print('=== %s ===' % c)
            print(run(t, c).decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
