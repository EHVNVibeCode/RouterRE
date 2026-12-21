#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
for c in [
    'cat /proc/mtd',
    'for d in mtd0 mtd1 mtd4 mtd5 mtd6 mtd7 mtd8; do echo -n "$d "; cat /sys/class/mtd/$d/flags /sys/class/mtd/$d/size 2>&1 | tr "\\n" " "; echo; done',
]:
    print(run(t, c).decode('latin1', 'replace'))
t.close()
