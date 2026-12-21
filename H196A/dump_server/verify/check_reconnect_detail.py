#!/usr/bin/env python3
"""READ-ONLY detail check: partition offsets, rc scripts, U-Boot env, tools."""
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')

for c in [
    'for i in /sys/class/mtd/mtd*; do echo $i off=$(cat $i/offset) size=$(cat $i/size) name=$(cat $i/name); done',
    'cat /etc/rc',
    'grep -rn "boot.sh" /etc /defcfg 2>&1',
    'which md5sum strings grep od hexdump cmp 2>&1',
    'cat /proc/version',
]:
    print('=== %s ===' % c)
    print(run(t, c, marker='__RO2__').decode('latin1', 'replace').replace('\r', '')[:7000])
    print('')

# U-Boot env text around 0xC0000
raw = run(t, 'hexdump -C -s 0xC0000 -n 4096 /dev/mtd0', marker='__RO2__').decode('latin1', 'replace').replace('\r', '')
hx = ''
for line in raw.splitlines():
    p = line.strip().split()
    if p and re.fullmatch(r'[0-9a-f]{8}', p[0]):
        hx += ''.join(x for x in p[1:] if re.fullmatch(r'[0-9a-f]{2}', x))
env = bytes.fromhex(hx)
print('=== U-BOOT ENV (0xC0000, %d bytes) ===' % len(env))
print(env.decode('latin1', 'replace'))
t.close()
