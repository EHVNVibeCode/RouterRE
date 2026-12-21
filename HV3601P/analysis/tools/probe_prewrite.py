import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\prewrite_check.txt'
cmds = [
    "hexdump -C -s 0x103c400 -n 2048 /dev/mtd8",
    "for b in 0 1 2 3 4 5 6 7; do echo -n \"bb$b=\"; cat /sys/class/mtd/mtd8/bbtblocks 2>/dev/null; break; done",
    "ls /sys/class/mtd/mtd8/",
]
def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
