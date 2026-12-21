import sys, os, re, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\live_probe.txt'

def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

cmds = [
    "cat /proc/532/stat; cat /proc/534/stat",
    "cat /proc/532/cmdline; echo; cat /proc/534/cmdline; echo",
    "ls -la /var/tmp /usercfg /defcfg /CuInform/bin /CuInform/conf /wlan",
    "test -f /var/tmp/db_Decry_cfg.xml && wc -c < /var/tmp/db_Decry_cfg.xml || echo NO_DECRY",
    "test -f /var/tmp/b.txt && cat /var/tmp/b.txt || echo NO_BTXT",
    "cat /proc/534/environ | tr '\\0' '\\n'",
    "ls -la /proc/534/fd 2>/dev/null",
    "mount | grep -E 'mtd8|root'",
    # thử remount rw rootfs (ghi thu 1 file roi xoa ngay)
    "mount -o remount,rw / ; echo REMOUNT_RC=$?; touch /etc/.rwtest 2>&1; echo TOUCH_RC=$?; ls -l /etc/.rwtest 2>&1; sync; rm -f /etc/.rwtest; mount -o remount,ro / ; echo RO_RC=$?",
    "mount | grep -E 'mtd8|root'",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    txt = r.decode('latin1', 'replace')
    buf.append('===CMD %s===\n%s\n' % (c, txt))
    print('done:', c[:70], flush=True)
t.close()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT, os.path.getsize(OUT))
