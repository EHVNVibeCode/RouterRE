import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\ksym_pdt.txt'
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=120):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.6,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__')
    return s[:i] if i>=0 else s
t=login(HOST,'admin','admin')
try:
    cmds=[
     "cat /proc/kallsyms | grep -i 'pdt' | sed -n '1,200p'; echo ---A",
     "cat /proc/kallsyms | grep -i -E 'ver_info|verinfo|version_info|versioninfo|bootpara|boot_para|search_info|WhichImg|whichimg' | sed -n '1,200p'; echo ---B",
     "cat /proc/kallsyms | grep -i -E '^c04[0-9a-f]{4} . (ver|version|pdt|boot|bank|img|nand|flash)' | sed -n '1,300p'; echo ---C",
    ]
    for c in cmds:
        log('=== '+c); log(txt(run_m(t,c,240)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
