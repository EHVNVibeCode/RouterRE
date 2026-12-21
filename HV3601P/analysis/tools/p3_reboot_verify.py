#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reboot router va kiem tra bank dang boot + hook + feature."""
import os
import re
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

HOST = '192.168.22.253'


def wait_port(timeout=360):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            s = socket.create_connection((HOST, 23), timeout=2)
            s.close()
            return time.time() - t0
        except OSError:
            time.sleep(3)
    return None


def main():
    t = login(HOST, 'admin', 'admin')
    print('gui reboot...', flush=True)
    t.send('sync; reboot\n')
    time.sleep(2)
    t.close()
    dt = wait_port()
    if dt is None:
        raise SystemExit('ROUTER KHONG LEN LAI')
    print('telnet len lai sau %.0f giay; doi feature chay (uptime>=60s)...' % dt, flush=True)
    time.sleep(100)
    t = login(HOST, 'admin', 'admin')
    checks = [
        'cat /proc/zte/verinfo/versionstates | grep -E "currentverphyaddr|curverIsBad|IsCurrentVersion"',
        'cat /etc/inittab',
        'cat /usercfg/boot.log 2>/dev/null',
        'grep other /proc/mtd; mount | grep other; df -k /mnt/other 2>/dev/null',
        'ps | grep -E "cloudflared|watchdog.sh"',
    ]
    try:
        for c in checks:
            t.send(c + '; echo __C__\n')
            time.sleep(0.3)
            r = t.read_until([b'__C__'], idle=0.8, total=120)
            print('\n=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
        # ket luan bank
        t.send('cat /proc/zte/verinfo/versionstates; echo __C__\n')
        time.sleep(0.3)
        vs = t.read_until([b'__C__'], idle=0.8, total=60).decode('latin1', 'replace')
        m = re.search(r'currentverphyaddr\s*:\s*0x([0-9a-fA-F]+)', vs)
        cur = m.group(1).lower() if m else '?'
        print('\n==== KET LUAN ====')
        print('currentverphyaddr = 0x%s' % cur)
        if cur == '00700000':
            print('BANK A — KHONG nhay bank. HOOK DUOC CHAP NHAN.')
        elif cur == '02500000':
            print('BANK B — DA NHAY BANK => LOI. Can khoi phuc bank A va lam lai.')
        else:
            print('BANK KHONG XAC DINH — can kiem tra tay.')
    finally:
        t.close()


if __name__ == '__main__':
    main()
