import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mtd11_write_test.txt'
cmds = [
    "hexdump -C -s 0x0 -n 64 /dev/mtd11",
    "chmod 755 /tmp/wmtd11; /tmp/wmtd11; echo \"WRET=$?\"",
    "hexdump -C -s 0x0 -n 96 /dev/mtd11",
    "hexdump -C -s 0x7f0 -n 64 /dev/mtd11",
    "for f in ecc_failures corrected_bits bad_blocks; do echo -n \"$f=\"; cat /sys/class/mtd/mtd11/$f 2>/dev/null; echo; done",
]


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
