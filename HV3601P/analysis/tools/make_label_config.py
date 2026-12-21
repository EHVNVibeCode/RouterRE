#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tao config.bin HV3601P voi cac gia tri tren nhan (SSID/mat khau/admin/MAC)."""
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(r'Z:\VMShare\Router\HV3601P\analysis\out\fetched')
SRC_XML = OUT / 'config_from_user.xml'
DST_XML = OUT / 'config_label.xml'
DST_BIN = OUT / 'config_label.bin'
ENC = r'Z:\VMShare\Router\encode_config.py'
KEY = 'bbed9f4aa512a75a7189e19a2d92053574109f459ef7a2a697dbb22e7f344bc9'
IV = '55fde8844142f4f85079ae4c8d4c3f36'


def rep(s, old, new, expected):
    n = s.count(old)
    assert n == expected, 'expected %d of %r, got %d' % (expected, old, n)
    print('  %-46s %d -> %d' % (old[:44], n, n))
    return s.replace(old, new)


def main():
    s = SRC_XML.read_text(errors='replace')
    print('source XML bytes', len(s))

    print('Ap dung thay doi:')
    # 2.4G (AP1) + 5G (AP5, duoi _5G tu WLANSetting.ESSIDSuffix)
    s = rep(s, '<DM name="ESSID" val="PTC_HV3601P_VT"/>',
            '<DM name="ESSID" val="VIETTEL_tytc6kH2"/>', 2)
    # mat khau wifi ( cac AP )
    s = rep(s, '<DM name="KeyPassphrase" val="<wifi-password>"/>',
            '<DM name="KeyPassphrase" val="HKhGDYFu"/>', 8)
    # mat khau web admin ( AppID=1 )
    s = rep(s, '<DM name="Pass" val="<wifi-password>"/>',
            '<DM name="Pass" val="ZTEGQ5900802"/>', 1)
    # MAC theo nhan
    s = rep(s, 'c0:49:43:5f:a6:77', 'c8:98:28:40:59:0d', 6)
    s = rep(s, 'C049435FA677', 'C8982840590D', 2)

    # tat SSID Netsphere con lai ( WLANCfg row 9 = RADIO2.BSS1 )
    pat = re.compile(
        r'(<Row No="9">\s*<DM name="ViewName" val="DEV\.WIFI\.RADIO2\.BSS1"/>'
        r'\s*<DM name="LANDViewName" val="DEV\.WIFI"/>'
        r'\s*<DM name="InstExist" val="1"/>'
        r'\s*<DM name="Enable" val=")1(")')
    s, n = pat.subn(r'\g<1>0\g<2>', s)
    assert n == 1, 'row9 enable patch count=%d' % n
    print('  %-46s %d -> 0' % ('WLANCfg row9 (RADIO2.BSS1) Enable', n))

    DST_XML.write_text(s, encoding='utf-8')
    print('wrote', DST_XML)

    cmd = [sys.executable, ENC, '--key-hex', KEY, '--iv-hex', IV,
           str(DST_XML), str(DST_BIN)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr)
        raise SystemExit('encode failed')
    print('wrote', DST_BIN, DST_BIN.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
