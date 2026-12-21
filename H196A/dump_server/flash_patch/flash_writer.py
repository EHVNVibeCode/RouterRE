#!/usr/bin/env python3
"""Upload payload + writer ELF to router, run it, print exit code."""
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

payload = sys.argv[1]      # filename on HTTP server / router /tmp
elf = sys.argv[2]          # ELF filename on HTTP server
wait = float(sys.argv[3]) if len(sys.argv) > 3 else 20.0

t = login('192.168.33.1', 'admin', '<password>')
for fn, dst in [(payload, '/tmp/' + payload), (elf, '/tmp/wr.elf')]:
    r = run(t, 'wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, fn))
    print(r.decode('latin1', 'replace').strip())
print(run(t, 'chmod +x /tmp/wr.elf').decode('latin1', 'replace').strip())
r = run(t, 'ls -l /tmp/%s /tmp/wr.elf' % payload)
print(r.decode('latin1', 'replace').strip())
t.send('sync; /tmp/wr.elf; echo RC=$?; echo MARKEND\n')
buf = b''
t0 = time.time()
while time.time() - t0 < wait:
    buf += t.read(0.4)
print('elapsed %.1fs' % (time.time() - t0))
print(buf.decode('latin1', 'replace').replace('\r', ''))
t.close()
