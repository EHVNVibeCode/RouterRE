import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\revert_router.txt'
cmds = [
    "umount /mnt/rootrw; echo \"UMNT=$?\"; rmdir /mnt/rootrw 2>/dev/null; cat /proc/mounts | grep rootrw; echo done",
    "chmod 755 /tmp/erase11; /tmp/erase11; echo \"ERASE=$?\"",
    "hexdump -C -v -s 0x0 -n 64 /dev/mtd11",
]


def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=1.0, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
