#!/usr/bin/env python3
"""READ-ONLY reconnaissance on the recovered old H196A (192.168.33.1).
No flash writes, no ELF upload, no reboot."""
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
print('=== BANNER ===')
print(t.banner.decode('latin1', 'replace')[-300:])

CMDS = [
    'id',
    'uname -a',
    'uptime',
    'cat /proc/mtd',
    'cat /proc/cmdline',
    'free',
    'dmesg | grep -i -E "mtd|jffs2|kernel"',
    'mount',
    '',
    'cat /etc/inittab',
    'grep -n "defcfg\\|boot.sh" /etc/inittab',
    'ls -l /defcfg',
    'cat /defcfg/boot.sh',
    'cat /defcfg/boot.log 2>&1; echo RC=$?',
    '',
    'hexdump -C -s 0xC0000 -n 160 /dev/mtd0',
    'hexdump -C -s 0x700020 -n 64 /dev/mtd0',
    'hexdump -C -s 0x2000020 -n 64 /dev/mtd0',
    'hexdump -C -s 0xA00360 -n 16 /dev/mtd0',
    'hexdump -C -s 0x2300360 -n 16 /dev/mtd0',
    'hexdump -C -s 0x196003C -n 16 /dev/mtd0',
    'hexdump -C -s 0x396003C -n 16 /dev/mtd0',
    'hexdump -C -s 0x706608 -n 16 /dev/mtd0',
    'hexdump -C -s 0xA01CF0 -n 16 /dev/mtd0',
    'hexdump -C -s 0x202D4 -n 48 /dev/mtd0',
    'hexdump -C -s 0x5DED4 -n 32 /dev/mtd0',
    'hexdump -C -s 0x3280000 -n 32 /dev/mtd0',
    'hexdump -C -s 0x4800000 -n 32 /dev/mtd0',
]
for c in CMDS:
    if not c:
        print('')
        continue
    print('=== %s ===' % c)
    out = run(t, c, marker='__RO__')
    print(out.decode('latin1', 'replace').replace('\r', '')[:4000])
t.close()
