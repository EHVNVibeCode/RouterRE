import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

# usage: push_run.py <localfile> <remotepath> <logfile> [extra shell cmds...]
local = sys.argv[1]
remote = sys.argv[2]
logf = sys.argv[3]
extra = sys.argv[4:]

data = open(local, 'rb').read()
esc = "".join("\\%03o" % b for b in data)

cmds = ["printf '" + esc + "' > " + remote + "; echo WRC=$?; ls -l " + remote]
cmds += extra

def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.7, total=total)

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c[:160] + ('...' if len(c) > 160 else ''), r.decode('latin1', 'replace')))
    print('done:', c[:60], flush=True)
t.close()
with open(logf, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', logf)
