#!/usr/bin/env python3
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run
t = login('192.168.33.1', 'admin', '<password>')
for n in [16, 256, 4096, 65536, 131072]:
    c = 'hexdump -s 0x40000000 -n %d -v -e \'1/1 "%%02x"\' /dev/mem > /dev/null 2>&1; echo RC=$?' % n
    print(n, run(t, c).decode('latin1', 'replace').replace('\r', '').strip()[-80:])
t.close()
