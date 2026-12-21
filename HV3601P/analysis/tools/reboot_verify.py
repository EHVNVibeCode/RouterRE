import sys, os, time, socket
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\reboot_verify.txt'
buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def port_open(host, port=23, t=2):
    try:
        s = socket.create_connection((host, port), timeout=t)
        s.close()
        return True
    except Exception:
        return False


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


log('== send reboot ==')
t = login(HOST, 'admin', 'admin')
try:
    t.send("sync; reboot\n")
    time.sleep(2)
    try:
        t.close()
    except Exception:
        pass
except Exception as e:
    log('reboot send exception: %s' % e)

log('== wait for telnet to come back (up to 300s) ==')
t0 = time.time()
up = False
while time.time() - t0 < 300:
    time.sleep(3)
    if port_open(HOST):
        up = True
        log('port 23 open after %.0fs' % (time.time() - t0))
        break
if not up:
    log('DEVICE DID NOT COME BACK after 300s')
    open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
    sys.exit(1)

# doi them cho init on dinh
time.sleep(5)
t = login(HOST, 'admin', 'admin')
try:
    cmds = [
        "uptime; cat /proc/uptime",
        "cat /etc/inittab",
        "ls -l /usercfg/boot.log; echo ---; cat /usercfg/boot.log",
        "mount | grep -E 'root|usercfg|mtd4|mtd8'",
        "cat /proc/mtd",
        "id; uname -a",
        "ls -l /sbin/wpa_supplicant /usr/bin/which /var/tmp 2>&1",
        "hexdump -C -s $((0x103c308)) -n 48 /dev/mtd8 2>&1",
    ]
    for c in cmds:
        log('\n=== %s ===' % c)
        log(txt(run_m(t, c, total=120)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
