import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\rootrw_probe.txt'

def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

cmds = [
    "dmesg | tail -n 25",
    "cat /sys/block/mtdblock8/ro 2>/dev/null; cat /proc/mtd",
    # 1) thu remount voi device cu the
    "mount -o remount,rw /dev/mtdblock8 / ; echo REMOUNT_DEV_RC=$?; touch /etc/.rwtest 2>&1; echo TOUCH_RC=$?; ls -l /etc/.rwtest 2>&1; sync; rm -f /etc/.rwtest; mount -o remount,ro /dev/mtdblock8 /",
    "mount | grep ' / '",
    # 2) thu mount lan 2 voi -o rw
    "mkdir -p /tmp/rw; mount -t jffs2 -o rw /dev/mtdblock8 /tmp/rw; echo MOUNT2_RC=$?; mount | grep /tmp/rw; touch /tmp/rw/etc/.rwtest2 2>&1; echo TOUCH2_RC=$?; ls -l /tmp/rw/etc/.rwtest2 2>&1",
    "sync; rm -f /tmp/rw/etc/.rwtest2; umount /tmp/rw; echo UMOUNT_RC=$?; rmdir /tmp/rw",
    # 3) xem mount co ho tro remount khong
    "cat /proc/self/mountinfo | grep -E ' / |/usercfg'",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
    print('done:', c[:60], flush=True)
t.close()
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT)
