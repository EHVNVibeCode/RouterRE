#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for f in ['mtd4_patch.elf', 'cf_read.elf', 'boot.sh']:
    r = run(t, 'wget -O /defcfg/%s http://192.168.33.2:8000/%s 2>&1' % (f, f))
    print(f, r.decode('latin1', 'replace').strip().replace('\r', '')[:200])
for c in ['chmod +x /defcfg/boot.sh', 'ls -l /defcfg', 'cat /defcfg/boot.sh']:
    print('=== ' + c + ' ===')
    print(run(t, c).decode('latin1', 'replace')[:2500])
t.close()
