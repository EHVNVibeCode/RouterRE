import sys, os, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\post_boot_check.txt'
buf = []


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


t = None
for attempt in range(15):
    try:
        t = login(HOST, 'admin', 'admin')
        break
    except Exception as e:
        log('login attempt %d failed: %s' % (attempt + 1, e))
        time.sleep(5)
if t is None:
    log('KHONG LOGIN DUOC')
    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    sys.exit(1)

try:
    cmds = [
        "uptime; cat /proc/uptime",
        "cat /etc/inittab",
        "ls -l /usercfg/boot.log; echo ---; cat /usercfg/boot.log",
        "mount | grep -E 'root|usercfg|mtd4|mtd8'",
        "cat /proc/mtd",
        "id; uname -a",
        "ls -l /sbin/wpa_supplicant /usr/bin/which /usr/bin/xz /usr/sbin/chroot /var/tmp 2>&1",
        "hexdump -C -s $((0x103c308)) -n 48 /dev/mtd8 2>&1",
        "grep -n 'once' /etc/inittab 2>&1",
    ]
    for c in cmds:
        log('\n=== %s ===' % c)
        log(txt(run_m(t, c, total=120)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
