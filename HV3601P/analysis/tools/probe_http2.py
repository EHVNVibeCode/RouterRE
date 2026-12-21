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
        'ping -c 2 192.168.22.2; echo PG=$?',
        'wget -O /tmp/probe.txt http://192.168.22.2:8888/probe.txt; echo R=$?; cat /tmp/probe.txt 2>&1',
        'free',
        'df /tmp',
    ]
    for c in cmds:
        print('=== ' + c)
        print(txt(run(t, c, 120)))
finally:
    t.close()
