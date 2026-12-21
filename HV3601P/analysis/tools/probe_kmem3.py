import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\kmem_probe3.txt'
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
      "hexdump -s 0xc0696ddc -n 32 -v -e '1/1 \"%02x\"' /dev/kmem; echo RC=$?; echo ---A",
      "hexdump -s 0x40696ddc -n 32 -v -e '1/1 \"%02x\"' /dev/mem; echo RC=$?; echo ---B",
      "devmem2 0x40696DDC w; echo RC=$?; echo ---C",
      "hexdump -s 0x40008000 -n 16 -v -e '1/1 \"%02x\"' /dev/mem; echo RC=$?; echo ---D",
      "cat /proc/sys/kernel/kptr_restrict; cat /proc/sys/kernel/dmesg_restrict 2>/dev/null; echo ---E",
    ]
    for c in cmds:
        log('=== '+c); log(txt(run_m(t,c,90)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
