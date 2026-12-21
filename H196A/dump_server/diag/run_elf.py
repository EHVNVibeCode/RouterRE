#!/usr/bin/env python3
"""Chay ELF dump tren router qua telnet va in exit code."""
import sys
import time

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

elf = sys.argv[1] if len(sys.argv) > 1 else '/tmp/dm.elf'
t = login('192.168.33.1', 'admin', '<password>')
cmd = "%s; echo RC=$?; echo __M__" % elf
t.send(cmd)
t0 = time.time()
r = t.read_until([b'__M__'], idle=1.0, total=300)
print('elapsed %.1fs' % (time.time() - t0))
print(r.decode('latin1', 'replace'))
t.close()
