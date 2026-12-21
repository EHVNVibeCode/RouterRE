import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'


def run_m(t, cmd, total=60):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "ifconfig | sed -n '1,60p'",
    "route -n 2>&1; echo ---; cat /proc/net/route",
    "ping -c 1 -W 2 192.168.110.129 2>&1; echo PING1=$?",
    "ping -c 1 -W 2 192.168.190.132 2>&1; echo PING2=$?",
    "ping -c 1 -W 2 192.168.22.1 2>&1; echo PINGGW=$?",
    "cat /etc/resolv.conf 2>&1; echo ---; cat /etc/hosts 2>&1",
    "which wget tftp; wget --help 2>&1 | sed -n '1,20p'",
]
t = login(HOST, 'admin', 'admin')
for c in cmds:
    r = run_m(t, c)
    print('=== %s ===' % c)
    print(r.decode('latin1', 'replace'))
t.close()
