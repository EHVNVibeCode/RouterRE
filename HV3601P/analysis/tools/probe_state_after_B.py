import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\notes\state_after_B.txt'
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=120):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.6,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__'); return s[:i] if i>=0 else s

t=login(HOST,'admin','admin')
try:
    cmds=[
      "cat /proc/cmdline",
      "cat /proc/zte/verinfo/versionstates | sed -n '1,40p'",
      "echo ---mtd2 head---; hexdump -s 0 -n 704 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd2",
      "echo ---env mtd1 0xc0000---; hexdump -s $((0xc0000)) -n 768 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd1",
      "echo ---mtd0 0x1a80000---; hexdump -s $((0x1a80000)) -n 16 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd0",
      "echo ---mtd0 0x3880000---; hexdump -s $((0x3880000)) -n 16 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd0",
      "echo ---mtd8 inittab node---; hexdump -s $((0x103c308)) -n 48 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd8",
      "echo ---mtd8 first---; hexdump -s 0 -n 16 -v -e '16/1 \"%02x\" \"\\n\"' /dev/mtd8",
    ]
    for c in cmds:
        log('\n=== '+c); log(txt(run_m(t,c,200)))
finally:
    t.close()
open(OUT,'w',encoding='utf-8',newline='\n').write(''.join(buf))
print('WROTE',OUT)
