#!/usr/bin/env python3
"""Reboot into bank A and wait for telnet to come back."""
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
print('sending reboot...', flush=True)
t.send('sync; reboot\n')
time.sleep(2)
t.close()

deadline = time.time() + 210
attempt = 0
while time.time() < deadline:
    attempt += 1
    try:
        t = login('192.168.33.1', 'admin', '<password>', port=23)
        banner = t.banner.decode('latin1', 'replace')
        print('BACK UP after %d attempts (%.1fs)' % (attempt, 0), flush=True)
        print('banner tail:', banner[-160:], flush=True)
        for c in ['cat /proc/mtd', 'cat /proc/cmdline', 'hexdump -C -s 0xC0200 -n 48 /dev/mtd0',
                  'cat /etc/inittab', 'cat /defcfg/boot.log 2>&1']:
            print('=== %s ===' % c, flush=True)
            print(run(t, c, marker='__RB__').decode('latin1', 'replace').replace('\r', '')[:1200], flush=True)
        t.close()
        break
    except Exception as e:
        if attempt % 5 == 0:
            print('  still down (%d): %s' % (attempt, type(e).__name__), flush=True)
        time.sleep(5)
else:
    print('DID NOT COME BACK within 210s', flush=True)
