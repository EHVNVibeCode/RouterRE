import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\spifc_regs_full.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


cmds = []
cmds.append("ls -l /dev/mtd* | sed -n '1,80p'")

# cross-read tests
for dev in ['/dev/mtd0', '/dev/mtd8', '/dev/mtd8ro', '/dev/mtdblock8']:
    for off in [0xA60000, 0x700000, 0x0]:
        cmds.append("echo '--- %s @0x%x'; hexdump -C -s 0x%x -n 64 %s 2>&1" % (dev, off, off, dev))

# full 4KB spifc register dump in 4 chunks of 256 words
for chunk in range(4):
    start = chunk * 256
    cmds.append("i=0; while [ $i -lt 256 ]; do a=$((0x94406000 + %d + i*4)); printf '%%04x ' $((%d + i*4)); devmem2 $a w 2>&1 | sed -n 's/.*: //p'; i=$((i+1)); done" % (start * 4, start * 4))

t = login(HOST, 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    txt = r.decode('latin1', 'replace')
    buf.append('===CMD %s===\n%s\n' % (c, txt))
    print('done:', c[:70], flush=True)
t.close()

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT, os.path.getsize(OUT))
