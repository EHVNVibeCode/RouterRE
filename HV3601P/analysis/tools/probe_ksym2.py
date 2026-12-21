import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\ksym_probe2.txt'
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=180):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.6,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__')
    return s[:i] if i>=0 else s
t=login(HOST,'admin','admin')
try:
    cmds=[
      "cat /proc/kallsyms | grep -i -E 'cspver|verinfo|versionstates|backver|curver|syn_version' | sed -n '1,200p'; echo ---E1",
      "cat /proc/kallsyms | grep -i -E ' (csp|zte)' | sed -n '1,200p'; echo ---E2",
      "cat /proc/kallsyms | grep -i 'version' | sed -n '1,200p'; echo ---E3",
      "cat /proc/kallsyms | wc -l; echo ---E4",
    ]
    for c in cmds:
        log('=== CMD: '+c); log(txt(run_m(t,c,240)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
