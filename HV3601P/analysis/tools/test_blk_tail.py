import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\mtd8_blk_tail_tests.txt'
cmds = [
    "echo '--- ecc before ---'; for f in ecc_failures corrected_bits; do echo -n \"$f=\"; cat /sys/class/mtd/mtd8/$f; echo; done",
    "chmod 755 /tmp/w8_d000; /tmp/w8_d000; echo \"D000=$?\"",
    "chmod 755 /tmp/w8_e000; /tmp/w8_e000; echo \"E000=$?\"",
    "hexdump -C -s 0x103d000 -n 32 /dev/mtd8",
    "hexdump -C -s 0x103e000 -n 32 /dev/mtd8",
    "for f in ecc_failures corrected_bits; do echo -n \"$f=\"; cat /sys/class/mtd/mtd8/$f; echo; done",
    "hexdump -C -s 0x103fff0 -n 16 /dev/mtd8",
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
