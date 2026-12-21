import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\mtd11_probe2.txt'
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
    "ls -l /var/log 2>&1",
    "which logread; logread 2>&1 | grep -i -E 'jffs2|mtd11|nand' | sed -n '1,60p'",
    "grep -i -E 'jffs2|mtd11|nand' /var/log/messages 2>&1 | sed -n '1,80p'",
    "ls /sys/class/mtd/mtd11/ 2>&1",
    "for i in 9 10 11; do echo \"-- mtd$i\"; for f in ecc_failures corrected_bits; do "
    "echo \"  $f=$(cat /sys/class/mtd/mtd$i/$f 2>&1)\"; done; done",
    "echo '--- mtdblock11 64B'; hexdump -C -n 64 /dev/mtdblock11; echo R=$?",
    "echo '--- mtdblock11 4K'; hexdump -C -n 4096 /dev/mtdblock11 | sed -n '1,6p'; echo R4K=$?",
    "echo '--- mtdblock10 64B'; hexdump -C -n 64 /dev/mtdblock10; echo R10=$?",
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
