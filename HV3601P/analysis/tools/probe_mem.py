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
    print(txt(run_m(t, 'ls -l /dev/mem /dev/kmem 2>&1; '
                       'cat /proc/sys/kernel/kptr_restrict 2>&1; '
                       'hexdump -C -s 0xc0225b94 -n 96 /dev/mem 2>&1')))
finally:
    t.close()
