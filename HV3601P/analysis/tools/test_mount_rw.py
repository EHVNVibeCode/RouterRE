import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mount_rw_test.txt'
cmds = [
    "mkdir -p /mnt/rootrw",
    "mount -t jffs2 /dev/mtdblock8 /mnt/rootrw; echo \"MNT=$?\"",
    "cat /proc/mounts | grep rootrw",
    "ls -l /mnt/rootrw/etc/inittab 2>&1",
    "cat /mnt/rootrw/etc/inittab 2>&1",
]


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
