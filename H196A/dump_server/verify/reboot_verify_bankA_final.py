#!/usr/bin/env python3
"""Reboot, verify the router came back on bank A, then restore bank B header."""
import sys
import time
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
print('sending reboot...', flush=True)
t.send('sync; reboot\n')
time.sleep(2)
t.close()

deadline = time.time() + 360
attempt = 0
while time.time() < deadline:
    attempt += 1
    try:
        t = login('192.168.33.1', 'admin', '<password>', port=23)
    except Exception as e:
        if attempt % 6 == 0:
            print('  still down (%d): %s' % (attempt, type(e).__name__), flush=True)
        time.sleep(5)
        continue

    print('UP after %d attempts (~%ds)' % (attempt, attempt * 5), flush=True)
    cmds = [
        'cat /proc/zte/verinfo/versionstates',
        'uname -a',
        'for i in 6 7 8 9; do echo -n "mtd$i off="; cat /sys/class/mtd/mtd$i/offset; done',
        'cat /proc/mtd',
        'grep -i storage /proc/mtd',
        'cat /proc/cmdline',
        'cat /etc/inittab',
        'cat /defcfg/boot.log',
        'grep storage /proc/mounts',
        'hexdump -C -s 0x196003C -n 4 /dev/mtd0',
        'hexdump -C -s 0x326003C -n 4 /dev/mtd0',
        'hexdump -C -s 0xC0200 -n 48 /dev/mtd0',
    ]
    for c in cmds:
        print('===', c, '===', flush=True)
        print(run(t, c, marker='__FA__').decode('latin1', 'replace').replace('\r', '')[:1800], flush=True)
    t.close()
    break
else:
    print('DID NOT COME BACK within 360s', flush=True)
