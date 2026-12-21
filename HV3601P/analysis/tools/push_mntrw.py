import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

LOCAL = r'Z:\VMShare\Router\analysis\tools\mntrw'
OUT = r'Z:\VMShare\Router\analysis\notes\remount_syscall.txt'

data = open(LOCAL, 'rb').read()
esc = "".join("\\%03o" % b for b in data)

cmds = [
    "printf '" + esc + "' > /tmp/mntrw; echo WRC=$?; ls -l /tmp/mntrw",
    "hexdump -C /tmp/mntrw",
    "chmod 755 /tmp/mntrw; /tmp/mntrw; echo MNT_RC=$?",
    "cat /proc/mounts | grep ' / '",
    "touch /etc/.rwtest; echo TOUCH_RC=$?; ls -l /etc/.rwtest 2>&1",
]


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.7, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c[:120] + ('...' if len(c) > 120 else ''), r.decode('latin1', 'replace')))
    print('done:', c[:60], flush=True)
t.close()
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT)
