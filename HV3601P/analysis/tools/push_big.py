import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

# usage: push_big.py <localfile> <remotepath> <logfile> [chunk_bytes]
local = sys.argv[1]
remote = sys.argv[2]
logf = sys.argv[3]
chunk = int(sys.argv[4]) if len(sys.argv) > 4 else 400

data = open(local, 'rb').read()
pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]

cmds = []
for i, p in enumerate(pieces):
    esc = "".join("\\%03o" % b for b in p)
    redir = '>' if i == 0 else '>>'
    cmds.append("printf '" + esc + "' " + redir + " " + remote)


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


t = login('192.168.22.253', 'admin', 'admin')
buf = []
for i, c in enumerate(cmds):
    r = run_m(t, c)
    print('chunk %d/%d' % (i + 1, len(cmds)), flush=True)
    buf.append('===CHUNK %d/%d===\n%s\n' % (i + 1, len(cmds), r.decode('latin1', 'replace')))
r = run_m(t, 'ls -l %s' % remote)
buf.append('===LS===\n%s\n' % r.decode('latin1', 'replace'))
print('sent %d chunks, %d bytes' % (len(cmds), len(data)))
t.close()
open(logf, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', logf)
