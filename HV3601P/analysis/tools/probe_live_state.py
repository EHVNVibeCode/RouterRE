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

HOST = '192.168.22.253'
t = login(HOST, 'admin', 'admin')
out = []
def log(s):
    print(s, flush=True)
    out.append(s)
try:
    for c in [
        "cat /proc/mtd",
        "cat /proc/cmdline",
        "mount | grep -E 'mtd|jffs'",
        "cat /proc/zte/verinfo/versionstates",
        "cat /proc/zte/verinfo/othersoftVersion",
        "cat /proc/zte/verinfo/softVersion",
        "ls -la /mnt /usercfg 2>&1 | sed -n '1,60p'",
        "cat /usercfg/boot.sh 2>&1",
        "cat /usercfg/boot.log 2>&1 | sed -n '1,40p'",
    ]:
        log('=== ' + c + ' ===')
        log(txt(run_m(t, c, 120)))
finally:
    t.close()
open(r'Z:\VMShare\Router\analysis\notes\live_state_now.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
