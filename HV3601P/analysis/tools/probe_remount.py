import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\remount_test.txt'

def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

cmds = [
    "mount -o remount,ro /wlan; echo RC1=$?; mount | grep /wlan; touch /wlan/.t 2>&1; echo T1=$?; rm -f /wlan/.t",
    "mount -o remount,rw /wlan; echo RC2=$?; mount | grep /wlan; touch /wlan/.t 2>&1; echo T2=$?; ls -l /wlan/.t 2>&1; sync; rm -f /wlan/.t",
    "mount | grep /wlan",
    "mount -o remount,rw / ; echo RC3=$?; cat /proc/mounts | grep ' / '",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
