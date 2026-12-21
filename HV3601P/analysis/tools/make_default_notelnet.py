#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tao config mac dinh (type 0) voi telnet TAT, chi ghi vao /defcfg."""
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(r'Z:\VMShare\Router\HV3601P\analysis\out\fetched')
SRC = OUT / 'config_root.xml'
XML = OUT / 'config_default_notelnet.xml'
BIN = OUT / 'config_default_notelnet.bin'
ENC = r'Z:\VMShare\Router\encode_config.py'


def rep(s, old, new):
    n = s.count(old)
    assert n == 1, 'expected 1 of %r, got %d' % (old, n)
    return s.replace(old, new)


def main():
    s = SRC.read_text(errors='replace')
    s = rep(s, '<DM name="TS_Enable" val="1"/>',
            '<DM name="TS_Enable" val="0"/>')
    # Lan_Enable co 2 cho; chi doi trong bang TelnetCfg
    m = re.search(r'(<Tbl name="TelnetCfg".*?</Tbl>)', s, re.S)
    assert m, 'TelnetCfg table not found'
    blk = m.group(1)
    blk2 = blk.replace('<DM name="Lan_Enable" val="1"/>',
                       '<DM name="Lan_Enable" val="0"/>')
    assert blk2 != blk
    s = s[:m.start(1)] + blk2 + s[m.end(1):]
    XML.write_text(s, encoding='utf-8')
    cmd = [sys.executable, ENC, '--payload-type', '0', '--force-no-key',
           str(XML), str(BIN)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        raise SystemExit(r.stderr)
    print('wrote', BIN, BIN.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
