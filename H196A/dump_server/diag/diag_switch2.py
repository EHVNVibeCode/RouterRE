#!/usr/bin/env python3
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

orig = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()


def parse(r):
    s = r.decode('latin1', 'replace').replace('\r', '')
    hx = ''
    for line in s.splitlines():
        p = line.strip().split()
        if len(p) >= 2 and re.fullmatch(r'[0-9a-f]{8}', p[0]):
            hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-f]{2}', x))
    return bytes.fromhex(hx)


t = login('192.168.33.1', 'admin', '<password>')
print(run(t, 'cat /proc/zte/verinfo/versionstates').decode('latin1', 'replace'))
for label, off, n in [
    ('env', 0xC0000, 0x300),
    ('hdrA', 0x1960000, 0x300),
    ('hdrB', 0x3260000, 0x300),
    ('blkA121', 0x1940000, 0x100),
    ('blkB121', 0x3240000, 0x100),
]:
    r = run(t, 'hexdump -C -s %d -n %d /dev/mtd0' % (off, n))
    got = parse(r)
    exp = orig[off:off + n]
    d = [i for i in range(min(len(got), len(exp))) if got[i] != exp[i]]
    print('%s diffs=%d first=%s' % (label, len(d), [hex(off + x) for x in d[:16]]))
    if label == 'env' and got:
        print('  env now:', ''.join(chr(c) if 32 <= c < 127 else '.' for c in got))
t.close()
