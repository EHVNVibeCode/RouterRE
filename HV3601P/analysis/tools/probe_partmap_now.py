import sys, os, re
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\live_partmap_now.txt'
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
    for c in [
        "cat /proc/mtd",
        "for i in 0 1 2 3 4 5 6 7 8 9 10 11; do echo -n \"mtd$i off=\"; cat /sys/class/mtd/mtd$i/offset; echo -n \" size=\"; cat /sys/class/mtd/mtd$i/size; echo -n \" name=\"; cat /sys/class/mtd/mtd$i/name; done",
        "cat /proc/cmdline",
        "cat /proc/mounts",
        "cat /proc/zte/verinfo/versionstates",
        "ls -la /usercfg/ 2>&1 | head -30",
        "cat /sys/class/mtd/mtd8/erasesize; cat /sys/class/mtd/mtd8/writesize 2>/dev/null",
    ]:
        log('=== %s ===' % c)
        log(txt(run_m(t, c, total=180)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
