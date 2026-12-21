#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tao config type 0 moi: web + telnet deu admin/admin."""
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(r'Z:\VMShare\Router')
OUT = BASE / 'HV3601P' / 'analysis' / 'out' / 'fetched'
SRC = OUT / 'db_user_cfg_now.xml'
XML = OUT / 'config_admin_admin.xml'
BIN = Path(r'C:\Users\EHVN\Downloads\config_admin_admin.bin')
VERIFY = OUT / 'config_admin_admin_verify.xml'
ENC = BASE / 'encode_config.py'
DEC = BASE / 'decode_config.py'


def main():
    s = SRC.read_text(encoding='utf-8')
    m = re.search(r'(<Tbl name="DevAuthInfo".*?</Tbl>)', s, re.S)
    if not m:
        raise SystemExit('khong tim thay DevAuthInfo')
    tbl = m.group(1)
    # chi doi Row No="0" (web admin) - cac row telnet da la admin/admin
    row = re.search(r'(<Row No="0">.*?</Row>)', tbl, re.S)
    if not row:
        raise SystemExit('khong tim thay Row 0')
    newrow, n = re.subn(r'(<DM name="Pass" val=")[^"]*(")', r'\1admin\2', row.group(1))
    if n != 1:
        raise SystemExit('so lan thay Pass khong dung: %d' % n)
    tbl_new = tbl[:row.start()] + newrow + tbl[row.end():]
    s = s[:m.start(1)] + tbl_new + s[m.end(1):]
    XML.write_text(s, encoding='utf-8')
    print('wrote', XML)

    subprocess.run([sys.executable, str(ENC), '--payload-type', '0',
                    '--force-no-key', str(XML), str(BIN)], check=True)
    print('wrote', BIN)

    subprocess.run([sys.executable, str(DEC), str(BIN), str(VERIFY)], check=True)
    v = VERIFY.read_text(encoding='utf-8')
    vtbl = re.search(r'<Tbl name="DevAuthInfo".*?</Tbl>', v, re.S).group(0)
    for rn in ('0', '2', '6'):
        rr = re.search(r'<Row No="%s">.*?</Row>' % rn, vtbl, re.S).group(0)
        app = re.search(r'name="AppID" val="([^"]*)"', rr).group(1)
        usr = re.search(r'name="User" val="([^"]*)"', rr).group(1)
        pwd = re.search(r'name="Pass" val="([^"]*)"', rr).group(1)
        print('row%s AppID=%s %s/%s' % (rn, app, usr, pwd))
    print('WIFI upstream:',
          re.search(r'name="ESSID" val="([^"]*)"', v).group(1))
    print('LAN IP:',
          re.search(r'name="IPAddress" val="([^"]*)"', v).group(1))


if __name__ == '__main__':
    main()
