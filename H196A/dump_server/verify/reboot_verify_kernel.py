#!/usr/bin/env python3
"""Reboot into the patched bank A kernel and verify the new storage partition."""
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
print('sending reboot...', flush=True)
t.send('sync; reboot\n')
time.sleep(2)
t.close()

deadline = time.time() + 240
attempt = 0
while time.time() < deadline:
    attempt += 1
    try:
        t = login('192.168.33.1', 'admin', '<password>')
        print('UP after %d attempts (~%ds)' % (attempt, attempt * 5), flush=True)
        for c in [
            'uname -a',
            'cat /proc/mtd',
            'grep -i storage /proc/mtd',
            'ls -l /dev/mtd9 2>&1',
            'cat /proc/cmdline',
            'cat /etc/inittab',
            'cat /defcfg/boot.log',
            'hexdump -C -s 0xA00360 -n 16 /dev/mtd0',
            'free',
        ]:
            print('=== %s ===' % c, flush=True)
            print(run(t, c, marker='__KV__').decode('latin1', 'replace').replace('\r', '')[:1600], flush=True)
        r = run(t, 'cat /proc/zte/verinfo/versionstates', marker='__KV__').decode('latin1', 'replace')
        print('=== versionstates (filtered) ===', flush=True)
        print('\n'.join(l for l in r.splitlines()
                        if any(k in l for k in ['PhyAddr', 'curverIsBad', 'IsCurrentVersion', 'SerialNumber']))[:900], flush=True)
        t.close()
        break
    except Exception as e:
        if attempt % 5 == 0:
            print('  still down (%d): %s' % (attempt, type(e).__name__), flush=True)
        time.sleep(5)
else:
    print('DID NOT COME BACK within 240s', flush=True)
