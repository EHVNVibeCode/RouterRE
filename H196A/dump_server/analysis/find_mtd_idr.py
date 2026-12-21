#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'grep -i mtd_idr /proc/kallsyms 2>&1',
    'grep -i idr /proc/kallsyms 2>&1',
    'grep -i "mtd_table\\|mtd_devs\\|mtd_notifier" /proc/kallsyms 2>&1',
    'cat /proc/iomem 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c, ).decode('latin1', 'replace')[:10000])
t.close()
