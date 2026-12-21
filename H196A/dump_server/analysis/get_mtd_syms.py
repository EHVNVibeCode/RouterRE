#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'grep -E "add_mtd_partitions|mtd_device_register|add_mtd_device|parse_mtd_partitions" /proc/kallsyms',
    'grep -i "partition" /proc/kallsyms',
]:
    print('===', c, '===')
    print(run(t, c, marker='__K__').decode('latin1', 'replace')[:4000])
t.close()
