#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/zte/verinfo/versionstates',
    'ls -laR /proc/zte 2>&1',
    'cat /proc/zte/verinfo/* 2>&1',
    'hexdump -C -s 0x19601F0 -n 16 /dev/mtd0',
    'hexdump -C -s 0x32601F0 -n 16 /dev/mtd0',
    'hexdump -C -s 0xC0000 -n 16 /dev/mtd0',
]:
    print('===', c, '===')
    print(run(t, c, marker='__VI__').decode('latin1', 'replace').replace('\r', '')[:3000])
t.close()
