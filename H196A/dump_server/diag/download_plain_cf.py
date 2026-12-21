#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login

t = login('192.168.33.1', 'admin', '<password>')
t.send('rm -f /var/cfp; wget -O /var/cfp http://192.168.33.2:8000/cloudflared_plain; echo WGETDONE\n')
buf = b''
t0 = time.time()
while time.time() - t0 < 180:
    buf += t.read(1.0)
    if b'WGETDONE' in buf:
        break
print('elapsed %.1fs' % (time.time() - t0))
print(buf.decode('latin1', 'replace')[-500:])
t.close()
