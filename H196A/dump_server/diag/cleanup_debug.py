#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'ls -l /tmp/w1.elf /tmp/w2.elf /tmp/erase_cf.bin /tmp/rootfs_block121_orig.bin 2>&1',
    'hexdump -C -n 16 /tmp/erase_cf.bin 2>&1',
    'hexdump -C -n 16 /tmp/rootfs_block121_orig.bin 2>&1',
    'hexdump -C -n 16 /tmp/w1.elf 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:1500])
t.close()
