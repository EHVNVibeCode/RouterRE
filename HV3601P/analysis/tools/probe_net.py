import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login


def run(t, c, total=60):
    t.send(c + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(r):
    s = r.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


t = login('192.168.22.253', 'admin', 'admin')
try:
    cmds = [
        'cat /proc/net/arp',
        'netstat -tn 2>&1 | sed -n "1,25p"',
        'ping -c 1 -W 2 192.168.22.1; echo P1=$?',
        'ping -c 1 -W 2 192.168.110.129; echo P2=$?',
        'ping -c 1 -W 2 192.168.190.132; echo P3=$?',
    ]
    for c in cmds:
        print('=== ' + c)
        print(txt(run(t, c, 90)))
finally:
    t.close()
