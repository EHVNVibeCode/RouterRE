import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\space_probe.txt'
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

CMDS = [
    "df -k",
    "mount",
    "cat /proc/filesystems",
    "cat /proc/partitions",
    "ls -l /dev | grep -E 'mtd|loop|ubi|mapper'",
    "ls -l /dev/mtdblock* 2>&1",
    "cat /proc/modules 2>&1",
    "ls -l /lib/modules 2>&1; ls -l /lib/modules/*/ 2>&1 | head -40",
    "busybox --list | tr '\\n' ' '; echo",
    "which losetup mkfs.ext2 mke2fs mkfs.vfat mkfs.jffs2 insmod modprobe mount ubiattach dd 2>&1",
    "losetup 2>&1 | head -20",
    "ls -la /CuInform /CuInform/bin /CuInform/conf 2>&1",
    "df -k /CuInform/bin /CuInform/conf /usercfg /defcfg 2>&1",
    "ls -la /mnt 2>&1",
]

t = login(HOST, 'admin', 'admin')
try:
    for c in CMDS:
        log('=== ' + c)
        log(txt(run_m(t, c, 200)))
        log('')
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
