import os, struct, zlib, hashlib, sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from make_mtd_writer import build

HOST='192.168.22.253'
OUT=r'Z:\VMShare\Router\analysis\out'
BLK=0x20000
buf=[]
def log(s):
    print(s,flush=True); buf.append(s+'\n')
def run_m(t,cmd,total=240):
    t.send(cmd+"; echo __M''K__\n")
    return t.read_until([b'__MK__'],idle=0.5,total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__'); return s[:i] if i>=0 else s
def parse_hex(rb):
    import re
    s=txt(rb).replace('\r','')
    hx=''.join(l.strip() for l in s.split('\n') if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''
def read_bytes(t,dev,off,n,total=900):
    return parse_hex(run_m(t,"hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"%(off,n,dev),total=total))
def push_batched(t,data,remote,chunk=400,batch=8):
    pieces=[data[i:i+chunk] for i in range(0,len(data),chunk)]
    nb=(len(pieces)+batch-1)//batch
    for b in range(0,len(pieces),batch):
        lines=[]
        for j,p in enumerate(pieces[b:b+batch]):
            idx=b+j; esc=''.join('\\%03o'%x for x in p)
            redir='>' if idx==0 else '>>'
            lines.append("printf '"+esc+"' "+redir+" "+remote)
        mk='__B%d__'%b; lines.append("echo __B''%d__"%b)
        t.send('\n'.join(lines)+'\n')
        r=t.read_until([mk.encode()],idle=0.8,total=240)
        if mk.encode() not in r: raise RuntimeError('batch %d missing'%(b//batch+1))
        print('    batch %d/%d'%(b//batch+1,nb),flush=True)

jobs=[('B_blk_restore',0x3880000,'block129_cipher_orig.bin'),
      ('B_hdr_restore',0x38A0000,'hdrblockB_full.bin')]
t=login(HOST,'admin','admin')
try:
    log('== restore bank B to original ==')
    for name,off,fn in jobs:
        payload=open(os.path.join(OUT,fn),'rb').read()
        elf,n=build(payload,off,'/dev/mtd0',do_erase=True,erase_len=BLK,do_write=True)
        remote='/tmp/r_%s'%name
        log('  push %s (%d bytes)'%(name,len(elf)))
        push_batched(t,elf,remote)
        back=read_bytes(t,remote,0,len(elf))
        log('    pullback match=%s sha=%s'%(back==elf, hashlib.sha256(back).hexdigest()[:16]))
        if back!=elf: raise SystemExit('PULLBACK MISMATCH '+name)
        r=run_m(t,"chmod 755 %s; sync; %s; echo WRET=$?; sync"%(remote,remote),900)
        log('    '+txt(r).strip().replace('\n',' '))
        got=read_bytes(t,'/dev/mtd0',off,BLK)
        log('    readback match=%s sha=%s'%(got==payload, hashlib.sha256(got).hexdigest()[:16]))
        if got!=payload: raise SystemExit('VERIFY FAILED '+name)
    h=read_bytes(t,'/dev/mtd0',0x38A0000,0x200)
    log('  header B now @0x48=0x%08x @0x1fc=0x%08x'%(int.from_bytes(h[0x48:0x4c],'little'),int.from_bytes(h[0x1fc:0x200],'little')))
finally:
    t.close()
open(r'Z:\VMShare\Router\analysis\notes\restore_B.txt','w',encoding='utf-8',newline='\n').write(''.join(buf))
print('DONE')
