import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\space_probe2.txt'
buf = []

def log(s):
    print(s, flush=True)
    buf.append(s + '\n')

def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)

def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s

CMDS = [
    "ls /sys/module | tr '\\n' ' '; echo",
    "ls -l /sys/module/mtd 2>&1; ls -l /sys/module/mtd/parameters 2>&1; cat /sys/module/mtd/parameters/* 2>&1",
    "ls -ld /sys/module/loop /sys/module/mtdblock /sys/module/mtdpart /sys/module/block2mtd /sys/module/ubifs /sys/module/ext4 /sys/module/overlay 2>&1",
    "ls -l /sys/block 2>&1",
    "cat /proc/devices",
    # test mount mtd11 as blank JFFS2
    ("mount -t jffs2 /dev/mtdblock11 /mnt; echo M=$?; "
     "df -k /mnt 2>&1; "
     "echo hello_nand > /mnt/_probe; echo W=$?; cat /mnt/_probe 2>&1; ls -la /mnt 2>&1; sync; "
     "rm -f /mnt/_probe; echo R=$?; "
     "umount /mnt; echo U=$?"),
    "df -k /mnt 2>&1",
]

t = login(HOST, 'admin', 'admin')
try:
    for c in CMDS:
        log('=== ' + c)
        log(txt(run_m(t, c, 240)))
        log('')
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
