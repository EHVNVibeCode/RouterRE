import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\verinfo_probe.txt'
buf = []

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
except Exception:
    pass


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


t = login(HOST, 'admin', 'admin')
try:
    cmds = [
        "ls -la /proc/zte 2>&1",
        "ls -la /proc/zte/verinfo 2>&1",
        "for f in /proc/zte/verinfo/*; do echo \"=== $f ===\"; cat $f; echo; done 2>&1",
        "find /proc -maxdepth 2 -name '*ver*' 2>/dev/null",
        "cat /proc/cmdline; echo; cat /proc/version",
        "ls -l /bin/fw_flashing /bin/boot_flashing /bin/syn_version 2>&1",
        "fw_flashing 2>&1; echo FWRET=$?",
        "syn_version 2>&1; echo SYNRET=$?",
    ]
    for c in cmds:
        log('=== %s ===' % c)
        log(txt(run_m(t, c, total=180)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
