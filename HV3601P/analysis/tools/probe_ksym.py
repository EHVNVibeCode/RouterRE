import sys, os, re
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\ksym_probe.txt'
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=120):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.6,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__')
    return s[:i] if i>=0 else s
try:
    t=login(HOST,'admin','admin')
except Exception as e:
    print('LOGIN FAIL',e); sys.exit(1)
try:
    for c in ["cat /proc/sys/kernel/kptr_restrict 2>/dev/null; echo ---",
              "cat /proc/kallsyms 2>/dev/null | grep -i -E 'version|verinfo|cspver|backver' | head -80; echo ---END1",
              "cat /proc/modules 2>/dev/null; echo ---END2",
              "ls -la /proc/kallsyms /proc/modules /dev/kmem /dev/mem 2>&1; echo ---END3",
              "cat /proc/zte/verinfo/versionstates; echo ---END4"]:
        log('=== CMD: '+c)
        log(txt(run_m(t,c,total=120)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
