import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\live_tail_full.txt'
cmds = [
    "hexdump -C -s 0x103c300 -n 15872 /dev/mtd8",
]


def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=1.2, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append(r.decode('latin1', 'replace'))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('lines:', len(''.join(buf).splitlines()))
