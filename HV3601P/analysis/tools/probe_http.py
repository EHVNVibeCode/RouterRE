import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login


def run(t, c, total=120):
    t.send(c + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(r):
    s = r.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


t = login('192.168.22.253', 'admin', 'admin')
try:
    cmds = [
        'wget -q -O /tmp/probe0.txt http://192.168.22.1:8888/probe.txt; echo R0=$?; cat /tmp/probe0.txt 2>&1',
        'route add -host 192.168.110.129 gw 192.168.22.1; echo RA=$?',
        'wget -q -O /tmp/probe1.txt http://192.168.110.129:8888/probe.txt; echo R1=$?; cat /tmp/probe1.txt 2>&1',
        'route del -host 192.168.110.129; echo RD=$?',
        'route add -host 192.168.190.132 gw 192.168.22.1; echo RB=$?',
        'wget -q -O /tmp/probe2.txt http://192.168.190.132:8888/probe.txt; echo R2=$?; cat /tmp/probe2.txt 2>&1',
        'route del -host 192.168.190.132; echo RE=$?',
    ]
    for c in cmds:
        print('=== ' + c)
        print(txt(run(t, c, 120)))
finally:
    t.close()
