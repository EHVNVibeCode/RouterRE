#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

orig = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/mtd',
    'cat /proc/cmdline',
    'free',
    'hexdump -C -s 0x3280000 -n 32 /dev/mtd0',
    'hexdump -C -s 0x4800000 -n 32 /dev/mtd0',
    'hexdump -C -s 0x7F00000 -n 32 /dev/mtd0',
    'hexdump -C -s 0x202D4 -n 32 /dev/mtd0',
    'hexdump -C -s 0x5DED4 -n 24 /dev/mtd0',
]:
    print('===', c, '===')
    print(run(t, c).decode('latin1', 'replace')[:1400])
print('=== U-Boot patch bytes (live vs backup) ===')
for off in [0x202D4, 0x5DED4]:
    # read via hexdump parse
    def parse(r):
        import re
        s = r.decode('latin1', 'replace').replace('\r', '')
        hx = ''
        for line in s.splitlines():
            p = line.strip().split()
            if len(p) >= 2 and re.fullmatch(r'[0-9a-f]{8}', p[0]):
                hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-f]{2}', x))
        return bytes.fromhex(hx)
    live = parse(run(t, 'hexdump -C -s %d -n 32 /dev/mtd0' % off))
    print(hex(off), 'LIVE', live.hex(' '))
    print('      BAK ', orig[off:off + 32].hex(' '))
    print('      SAME=', live == orig[off:off + 32])
t.close()
