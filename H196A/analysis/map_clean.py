r"""Ban do vung du lieu trong anh flash 128MB sach."""
import os,re,struct

MAIN = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_main128.bin"
CHUNK=0x10000
d=open(MAIN,"rb").read()
print("len",len(d))
# map data regions
start=None; regions=[]
for off in range(0,len(d),CHUNK):
    b=d[off:off+CHUNK]
    ne=any(x!=0xff for x in b)
    if ne and start is None: start=off
    elif not ne and start is not None:
        regions.append((start,off)); start=None
if start is not None: regions.append((start,len(d)))
for a,b in regions:
    print("  DATA %08x..%08x len=0x%x" % (a,b,b-a))

print("\n--- version headers 99 99 ---")
pat=bytes.fromhex("999999994444444455555555aaaaaaaa")
i=d.find(pat)
offs=[]
while i!=-1 and len(offs)<30:
    offs.append(i); i=d.find(pat,i+1)
for o in offs: print("  %08x" % o)

print("\n--- strings V9 ---")
i=d.find(b"V9.")
hits=[]
while i!=-1 and len(hits)<30:
    s=d[i:i+50].split(b"\0")[0]
    try: t=s.decode("ascii","ignore")
    except: t=""
    if len(t)>4: hits.append((i,t))
    i=d.find(b"V9.",i+1)
for o,t in hits[:25]: print("  %08x %r" % (o,t))

print("\n--- uImage magic ---")
pat=bytes.fromhex("27051956")
offs=[]; i=d.find(pat)
while i!=-1 and len(offs)<30:
    offs.append(i); i=d.find(pat,i+1)
for o in offs:
    magic,hcrc,ts,dsz,load,ep,dcrc=struct.unpack(">7I",d[o:o+28])
    nm=d[o+32:o+64].split(b"\0")[0]
    print("  %08x dsz=%d load=%08x name=%r" % (o,dsz,load,nm))
