#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chuyen router sang WISP: apcli0 (WiFi 2.4G) lam WAN, LAN giu DHCP 192.168.2.x."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login, run  # noqa: E402

SSID = 'VNPT CHI'
PSK = '<wifi-password>'
BR = 'br0'
WAN = 'apcli0'
MGMT = '192.168.2.253'
LANNET = '192.168.2.0/24'


def main():
    t = login('192.168.2.253', 'admin', 'admin')
    try:
        cmds = [
            # 1) dung watchdog cua feature bridge cu + vo hieu hoa no
            'kill $(cat /var/tmp/repeater.wd.pid) 2>/dev/null; rm -f /var/tmp/repeater.wd.pid; echo WD_KILLED',
            'mv /usercfg/features/60_repeater_bridge/apply.sh /usercfg/features/60_repeater_bridge/apply.sh.off 2>/dev/null; ls -l /usercfg/features/60_repeater_bridge/ | grep apply',
            # 2) khong de cspd dong bo SSID tu AP (se ghi de SSID ta set)
            'sendcmd 1 DB set STAIF 0 SyncEnable 0; echo SYNC=$?',
            # 3) STAProfile row 0 = card 1 (2.4GHz / apcli0)
            "sendcmd 1 DB set STAProfile 0 ESSID '%s'; echo SSID=$?" % SSID,
            "sendcmd 1 DB set STAProfile 0 WPAPSK '%s'; echo PSK=$?" % PSK,
            'sendcmd 1 DB set STAProfile 0 BSSID 00:00:00:00:00:00',
            'sendcmd 1 DB set STAProfile 0 AuthMode 6',
            'sendcmd 1 DB set STAProfile 0 EncrypType 2',
            'sendcmd 1 DB set STAProfile 0 WPA3AuthMode 2',
            'sendcmd 1 DB set STAProfile 0 CardBind 1',
            'sendcmd 1 DB set STAProfile 0 Valid 1; echo VALID=$?',
            # 4) luu + reload station
            'sendcmd 1 DB save; echo SAVE=$?',
            'sendcmd 1 wlan_mgr apcli 0; echo APCLI=$?',
        ]
        for c in cmds:
            r = run(t, c)
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))

        print('=== doi apcli0 associate (45s) ===')
        for i in range(15):
            time.sleep(3)
            r = run(t, "ip -4 addr show %s 2>/dev/null | grep inet; iw dev %s link 2>/dev/null | sed -n '1,3p'; ip route 2>/dev/null | sed -n '1,8p'" % (WAN, WAN))
            txt = r.decode('latin1', 'replace')
            if 'inet ' in txt and 'Not connected' not in txt:
                print('--- lan %d ---' % (i + 1))
                print(txt)
                break
        else:
            print('--- lan cuoi ---')
            print(txt)
    finally:
        t.close()


if __name__ == '__main__':
    main()
