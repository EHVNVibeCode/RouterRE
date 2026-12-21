#!/usr/bin/env python3
import sys
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'for i in 6 7 8 9; do echo -n "mtd$i off="; cat /sys/class/mtd/mtd$i/offset; done',
    'hexdump -C -s 0xC0000 -n 16 /dev/mtd0',
    'hexdump -C -s 0xC01D0 -n 64 /dev/mtd0',
    'hexdump -C -s 0x19601F0 -n 16 /dev/mtd0',
    'hexdump -C -s 0x32601F0 -n 16 /dev/mtd0',
    'cat /proc/zte/verinfo/versionstates',
]:
    print('===', c, '===')
    print(run(t, c, marker='__AB__').decode('latin1', 'replace').replace('\r', '')[:1500])
t.close()
