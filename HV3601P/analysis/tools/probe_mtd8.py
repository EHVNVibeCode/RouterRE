import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mtd8_info.txt'
cmds = [
    "for f in type writesize erasesize oobsize size flags; do echo -n \"$f=\"; cat /sys/class/mtd/mtd8/$f 2>/dev/null; echo; done",
    "cat /sys/class/mtd/mtd8/name",
    "hexdump -C -s 0x103c2f8 -n 32 /dev/mtd8",
    "hexdump -C -s 0x103c300 -n 32 /dev/mtd8",
    "hexdump -C -s 0x103ff00 -n 256 /dev/mtd8",
    "hexdump -C -s 0x4850d0 -n 32 /dev/mtd8",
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
