#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cap nhat token cloudflared tren router (khong in token ra output)."""
import datetime
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login, run  # noqa: E402

DEST = '/usercfg/features/70_cloudflared/apply.sh'
URL = 'http://192.168.2.1:18080/apply.sh'


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        # 1) kill stale apply.sh loop (con dung token cu)
        cmd = ('for p in /proc/[0-9]*; do c=$(tr "\\0" " " < $p/cmdline 2>/dev/null); '
               'case "$c" in *70_cloudflared/apply.sh*) kill ${p##*/} 2>/dev/null '
               '&& echo KILLED=${p##*/};; esac; done')
        print(run(t, cmd).decode('latin1', 'replace'))

        # 2) nhan script moi (token khong xuat hien trong lenh)
        for c in [
            'wget -O %s %s' % (DEST, URL),
            'chmod 755 %s; sh -n %s; echo SHN=$?' % (DEST, DEST),
            "awk -F= '/TUNNEL_TOKEN/{print \"TOKEN_LEN=\" length($2)}' %s" % DEST,
            '/mnt/other/cloudflared-ctl.sh stop',
        ]:
            print('=== %s ===' % c)
            print(run(t, c).decode('latin1', 'replace'))

        # 3) dat gio (TLS can gio dung)
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        c = 'date -u -s "%s"; date -u' % now
        print(run(t, c).decode('latin1', 'replace'))

        # 4) khoi dong lai apply.sh
        print(run(t, '/bin/sh %s; echo APPLY_RC=$?' % DEST).decode('latin1', 'replace'))
        for i in range(6):
            time.sleep(5)
            r = run(t, "ps | grep -c cloudflared.upx; ls /var/tmp/cflog 2>/dev/null | sed -n '1,8p'")
            print('--- check %d ---' % (i + 1))
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
