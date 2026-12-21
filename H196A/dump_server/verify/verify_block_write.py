#!/usr/bin/env python3
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

orig = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd8_decrypted.bin", "rb").read()
full = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()


def parse(r):
    s = r.decode("latin1", "replace").replace("\r", "")
    hx = ""
    for line in s.splitlines():
        line = line.strip()
        if re.fullmatch(r"[0-9a-fA-F]+", line):
            hx += line
    return bytes.fromhex(hx)


t = login('192.168.33.1', 'admin', '<password>')
for label, dev, off, expect in [
    ('plain', '/dev/mtd8', 0xF20000, orig[0xF20000:0xF20020]),
    ('cipher', '/dev/mtd0', 0xA20000 + 0xF20000, full[0xA20000 + 0xF20000:0xA20000 + 0xF20020]),
]:
    r = run(t, 'hexdump -s %d -n 32 -v -e \'16/1 "%%02x" "\\n"\' %s' % (off, dev))
    got = parse(r)
    print('%s got=%s' % (label, got.hex(' ')))
    print('%s exp=%s match=%s' % (label, expect.hex(' '), got == expect))
t.close()
