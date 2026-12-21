#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/mtd',
    'cat /proc/cmdline',
    'cat /proc/zte/verinfo/softVersion /proc/zte/verinfo/versionstates 2>&1',
    'ls /proc/zte 2>&1',
    'ls /proc/kallsyms 2>&1',
    'grep -i mtd /proc/kallsyms 2>&1 | head -40',
    'grep -i mtdparts /proc/cmdline /proc/self/environ 2>&1',
    'ls -la /dev/mtd*',
    'cat /sys/class/mtd/mtd0/name /sys/class/mtd/mtd0/flags',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace'))
t.close()
