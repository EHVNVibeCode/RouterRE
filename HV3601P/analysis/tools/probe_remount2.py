import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\remount_test2.txt'

def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

cmds = [
    "mount --help 2>&1",
    "cat /proc/mounts | grep /wlan",
    "mount -o remount,noatime /wlan; echo RC=$?; cat /proc/mounts | grep /wlan",
    "mount -o remount,ro -t jffs2 /dev/mtdblock3 /wlan; echo RC=$?; cat /proc/mounts | grep /wlan; touch /wlan/.t2 2>&1; echo T=$?; rm -f /wlan/.t2",
    "mount -o remount,rw -t jffs2 /dev/mtdblock8 /; echo RC=$?; cat /proc/mounts | grep ' / '; touch /etc/.t3 2>&1; echo T=$?; ls -l /etc/.t3 2>&1; sync; rm -f /etc/.t3",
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
