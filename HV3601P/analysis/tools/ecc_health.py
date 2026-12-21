import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\ecc_block_health.txt'
cmds = [
    "echo -n 'cb0='; cat /sys/class/mtd/mtd8/corrected_bits; hexdump -v -e '1/1 \"%02x\\n\"' -s 0x10380000 -n 32768 /dev/mtd8 > /dev/null; echo -n 'cb_after_blk129_32k='; cat /sys/class/mtd/mtd8/corrected_bits; echo -n ' ef='; cat /sys/class/mtd/mtd8/ecc_failures",
    "echo -n 'cb1='; cat /sys/class/mtd/mtd8/corrected_bits; hexdump -v -e '1/1 \"%02x\\n\"' -s 0x2000000 -n 32768 /dev/mtd8 > /dev/null; echo -n 'cb_after_far='; cat /sys/class/mtd/mtd8/corrected_bits",
    "echo -n 'cb11='; cat /sys/class/mtd/mtd11/corrected_bits; hexdump -v -e '1/1 \"%02x\\n\"' -s 0x1000 -n 32768 /dev/mtd11 > /dev/null; echo -n 'cb11_after='; cat /sys/class/mtd/mtd11/corrected_bits",
]


def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=1.0, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c[:70], r.decode('latin1', 'replace')))
t.close()
open(OUT, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print(open(OUT, encoding='utf-8').read())
