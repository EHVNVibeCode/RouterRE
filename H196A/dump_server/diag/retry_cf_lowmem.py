#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'rm -f /tmp/cf /tmp/cf_padded.bin /tmp/cforig /tmp/wr.elf /tmp/cfr.elf /tmp/blk_test.bin /tmp/blk_restore.bin /tmp/blk_rc.bin /tmp/dm.elf /tmp/do.elf /tmp/d8.elf /tmp/mr.elf /tmp/mp.elf /var/cfp',
    'grep MemAvailable /proc/meminfo',
    'free',
    'ls -l /tmp/cforig 2>&1',
]:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2000])
t.close()
