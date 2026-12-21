import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


t = login('192.168.22.253', 'admin', 'admin')
try:
    cmd = ('rm -f /tmp/kmsg; '
           'cat /proc/kmsg > /tmp/kmsg 2>&1 & KPID=$!; '
           'sleep 1; /tmp/addpart; echo RET=$?; sleep 2; '
           'kill $KPID 2>/dev/null; echo ---KMSG---; cat /tmp/kmsg')
    print(txt(run_m(t, cmd, 60)))
finally:
    t.close()
