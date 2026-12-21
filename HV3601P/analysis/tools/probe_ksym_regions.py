import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\ksym_regions.txt'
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
    pats=['^c04b','^c04c','^c04d','^c062','^c063','^c064','^c069','^c083']
    for p in pats:
        c="cat /proc/kallsyms | grep '%s' | sed -n '1,400p'; echo ---E"%p
        log('=== '+p); log(txt(run_m(t,c,240)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
