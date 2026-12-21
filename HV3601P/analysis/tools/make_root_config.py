#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sua config de telnet cho root: TelnetCfg.Level=1, mat khau admin/admin, MAC nhan."""
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(r'Z:\VMShare\Router\HV3601P\analysis\out\fetched')
SRC = OUT / 'config_telnet.xml'
DST_XML = OUT / 'config_root.xml'
DST_BIN = OUT / 'config_root.bin'
KEY = 'bbed9f4aa512a75a7189e19a2d92053574109f459ef7a2a697dbb22e7f344bc9'
IV = '55fde8844142f4f85079ae4c8d4c3f36'
ENC = r'Z:\VMShare\Router\encode_config.py'


def rep(s, old, new, expected=1):
    n = s.count(old)
    assert n == expected, 'expected %d got %d: %r' % (expected, n, old)
    return s.replace(old, new)


def set_row_pass(s, rowno, viewname, newpass):
    pat = re.compile(
        r'(<Row No="%s">\s*<DM name="ViewName" val="%s"/>.*?'
        r'<DM name="Pass" val=")[^"]*(")' % (rowno, viewname), re.S)
    s, n = pat.subn(r'\g<1>%s\g<2>' % newpass, s)
    assert n == 1, 'row %s patch count=%d' % (rowno, n)
    return s


def main():
    s = SRC.read_text(errors='replace')

    # Root shell: Level phai = 1 (Level=3 -> uid 500)
    s = rep(s, '<DM name="Level" val="3"/>', '<DM name="Level" val="1"/>')
    print('TelnetCfg.Level 3 -> 1')

    # Mat khau telnet (AppID=6, row 6) va CLI (AppID=2, row 2) = admin/admin.
    # Web admin (AppID=1, row 0) giu ZTEGQ5900802.
    s = set_row_pass(s, 2, 'IGD.AU3', 'admin')
    s = set_row_pass(s, 6, 'IGD.AU7', 'admin')
    print('DevAuthInfo row2/row6 Pass -> admin')

    # MAC day du ve MAC nhan
    s = rep(s, 'c0:49:43:5f:a6:77', 'c8:98:28:40:59:0d', 6)
    s = rep(s, 'c0:49:43:5f:a6:78', 'c8:98:28:40:59:0e', 1)
    s = rep(s, 'fe80::c249:43ff:fe5f:a677', 'fe80::ca98:28ff:fe40:590d', 1)
    print('MAC -> c8:98:28:40:59:0d')

    DST_XML.write_text(s, encoding='utf-8')
    cmd = [sys.executable, ENC, '--key-hex', KEY, '--iv-hex', IV,
           str(DST_XML), str(DST_BIN)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        raise SystemExit(r.stderr)
    print('wrote', DST_BIN, DST_BIN.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
