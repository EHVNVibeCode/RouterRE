#!/usr/bin/env python3
import re
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

t = login('192.168.33.1', 'admin', '<password>')
r = run(t, 'hexdump -s 0x4686a9e0 -n 128 -v -e \'16/4 "%08x " "\\n"\' /dev/mem')
s = r.decode('latin1', 'replace').replace('\r', '')
print(s)
# parse words
words = []
for line in s.splitlines():
    line = line.strip()
    if re.fullmatch(r'[0-9a-f]{8}( [0-9a-f]{8})*', line):
        words.extend(int(x, 16) for x in line.split())
for i, w in enumerate(words):
    print('slot[%2d] @%#x = %#010x  (phys %#x)' % (i - 2, 0x4686A9E0 + 8 + 4 * (i - 2), w, w - 0x80000000 if w else 0))
t.close()
