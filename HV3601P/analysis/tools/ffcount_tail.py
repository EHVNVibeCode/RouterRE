import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\live_tail_ffcount.txt'
PAT = "^[0-9a-f]*  ff ff ff ff  ff ff ff ff  ff ff ff ff  ff ff ff ff"

pages = [0x103c800, 0x103d000, 0x103d800, 0x103e000, 0x103e800, 0x103f000, 0x103f800]
cmds = []
for p in pages:
    cmds.append('echo -n "PAGE {:#x} allff_lines="; hexdump -C -v -s {:#x} -n 2048 /dev/mtd8 | grep -c "{}"'.format(p, p, PAT))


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
