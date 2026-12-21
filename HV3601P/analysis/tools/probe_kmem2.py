import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\kmem_probe2.txt'
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=60):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.6,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__')
    return s[:i] if i>=0 else s
t=login(HOST,'admin','admin')
try:
    cmds=[
      "devmem2 0x696DDC w; echo RC=$?; echo ---A",
      "devmem2 0x696DE0 w; echo RC=$?; echo ---B",
      "devmem2 0x696DDC b; echo RC=$?; echo ---C",
      "hexdump -s $((0x696DDC)) -n 16 -v -e '1/1 \"%02x\"' /dev/mem; echo RC=$?; echo ---D",
      "hexdump -s $((0xC0696DDC)) -n 16 -v -e '1/1 \"%02x\"' /dev/kmem; echo RC=$?; echo ---E",
      "cat /proc/iomem | sed -n '1,60p'; echo ---F",
    ]
    for c in cmds:
        log('=== '+c); log(txt(run_m(t,c,90)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
