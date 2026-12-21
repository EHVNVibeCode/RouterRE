import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mtd_flags.txt'

def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

cmds = [
    "for i in 1 2 3 4 5 6 7 8 9 10 11; do echo -n \"mtd$i flags=\"; cat /sys/class/mtd/mtd$i/flags; echo -n \" ro=\"; cat /sys/class/mtd/mtd$i/ro 2>/dev/null; echo; done",
    "cat /proc/mtd",
    "mkdir -p /tmp/rw; mount -t jffs2 -o rw /dev/mtdblock8 /tmp/rw 2>&1; echo RC=$?; cat /proc/mounts | grep /tmp/rw; umount /tmp/rw 2>/dev/null; rmdir /tmp/rw",
    "cat /proc/kmsg 2>/dev/null | head -c 0; echo KMSG_RC=$?",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
