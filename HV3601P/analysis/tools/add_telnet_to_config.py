#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Them mo telnet vao config.bin moi cua nguoi dung de tu nạp qua web UI."""
import subprocess
import sys
from pathlib import Path

OUT = Path(r'Z:\VMShare\Router\HV3601P\analysis\out\fetched')
SRC = OUT / 'config_user_new.xml'
KEY = 'bbed9f4aa512a75a7189e19a2d92053574109f459ef7a2a697dbb22e7f344bc9'
IV = '55fde8844142f4f85079ae4c8d4c3f36'
ENC = r'Z:\VMShare\Router\encode_config.py'


def rep(s, old, new, expected=1):
    n = s.count(old)
    assert n == expected, 'expected %d, got %d: %r' % (expected, n, old)
    return s.replace(old, new)


def encode(xml_path, bin_path):
    cmd = [sys.executable, ENC, '--key-hex', KEY, '--iv-hex', IV,
           str(xml_path), str(bin_path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        raise SystemExit(r.stderr)
    print('wrote', bin_path, bin_path.stat().st_size, 'bytes')


def main():
    s = SRC.read_text(errors='replace')

    # 1) Bat telnet: LAN, va ProcType=0 (tranh che do xu ly cu)
    s = rep(s, '<DM name="TS_Enable" val="0"/>',
            '<DM name="TS_Enable" val="1"/>')
    s = rep(s, '<DM name="Lan_Enable" val="0"/>',
            '<DM name="Lan_Enable" val="1"/>')
    s = rep(s, '<DM name="ProcType" val="1"/>',
            '<DM name="ProcType" val="0"/>')

    # 2) Mat khau telnet/CLI = mat khau tren nhan
    s = rep(s, '<DM name="Pass" val="<telnet-password>"/>',
            '<DM name="Pass" val="ZTEGQ5900802"/>')
    s = rep(s, '<DM name="Pass" val="<cli-password>"/>',
            '<DM name="Pass" val="ZTEGQ5900802"/>')

    x1 = OUT / 'config_telnet.xml'
    b1 = OUT / 'config_telnet.bin'
    x1.write_text(s, encoding='utf-8')
    print('--- config_telnet.bin ---')
    encode(x1, b1)

    # 3) Bien the tuy chon: doi MAC ve MAC nhan (day du cac truong)
    s2 = s
    s2 = rep(s2, 'c0:49:43:5f:a6:77', 'c8:98:28:40:59:0d', 6)
    s2 = rep(s2, 'c0:49:43:5f:a6:78', 'c8:98:28:40:59:0e', 1)
    s2 = rep(s2, 'fe80::c249:43ff:fe5f:a677', 'fe80::ca98:28ff:fe40:590d', 1)
    x2 = OUT / 'config_telnet_full_label.xml'
    b2 = OUT / 'config_telnet_full_label.bin'
    x2.write_text(s2, encoding='utf-8')
    print('\n--- config_telnet_full_label.bin (tuy chon) ---')
    encode(x2, b2)


if __name__ == '__main__':
    main()
