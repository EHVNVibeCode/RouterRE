import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\mtd11_probe.txt'
buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.7, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


CMDS = [
    "cat /proc/mtd",
    "for i in 9 10 11; do echo \"--- mtd$i\"; "
    "for f in name size erasesize writesize oobsize subpagesize type flags "
    "bad_blocks ecc_strength ecc_step_size; do "
    "v=$(cat /sys/class/mtd/mtd$i/$f 2>/dev/null); echo \"  $f=$v\"; done; done",
    "dmesg | tail -25",
    "echo '### mount rw'; mount -t jffs2 /dev/mtdblock11 /mnt 2>&1; echo M=$?; "
    "dmesg | tail -15; mount | grep ' /mnt '",
    "echo '### mount ro'; mount -t jffs2 -o ro /dev/mtdblock11 /mnt 2>&1; echo MRO=$?; "
    "dmesg | tail -15; mount | grep ' /mnt '; umount /mnt 2>&1",
    "echo '### hexdump mtd11 head'; "
    "hexdump -C -n 64 /dev/mtd11 2>&1",
]

t = login(HOST, 'admin', 'admin')
try:
    for c in CMDS:
        log('=== ' + c)
        log(txt(run_m(t, c, 300)))
        log('')
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
