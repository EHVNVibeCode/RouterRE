import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mtd_offsets.txt'
cmds = [
    "for i in 0 1 2 3 4 5 6 7 8 9 10 11; do echo -n \"mtd$i \"; cat /sys/class/mtd/mtd$i/offset 2>/dev/null; echo -n ' size='; cat /sys/class/mtd/mtd$i/size 2>/dev/null; echo -n ' name='; cat /sys/class/mtd/mtd$i/name 2>/dev/null; echo; done",
]


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=1.0, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append(r.decode('latin1', 'replace'))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
