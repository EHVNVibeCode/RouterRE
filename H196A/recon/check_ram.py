r"""Xac nhin RAM vat ly tu DTB memory node va iomem."""
import struct, re

MAIN = r"H196A\backups/firmware/H196A_P1N6_main128.bin"
d=open(MAIN,"rb").read()

# DTB at 0x9f7ba0 - find "memory" node structure with reg
off=0x9f7ba0
magic,tot,odt,ost,omem,orsv=struct.unpack(">6I",d[off:off+24])
dt=d[off:off+tot]
print("DTB total",tot,"struct off",odt,"strings off",ost)
strings=dt[ost:]
# find index of 'memory' and 'linux,usable-memory'
for w in [b"memory",b"linux,usable-memory",b"#address-cells",b"device_type"]:
    i=strings.find(b"\0"+w+b"\0")
    print(w,"idx",i)

# parse FDT structure to find memory node reg
structblk=dt[odt:ost]
p=0
depth=0
path=[]
while p < len(structblk):
    tag=struct.unpack(">I",structblk[p:p+4])[0]
    p+=4
    if tag==1:  # BEGIN_NODE
        name_end=structblk.find(b"\0",p)
        name=structblk[p:name_end].decode('latin1','replace')
        p=name_end+1
        p=(p+3)&~3
        path.append(name)
        if 'mem' in name.lower() or (path and path[0]==''):
            pass
        if name=='memory' or name=='':
            print("NODE",path)
    elif tag==2: # END_NODE
        if path: path.pop()
    elif tag==3: # PROP
        ln,na=struct.unpack(">II",structblk[p:p+8]); p+=8
        pname=structblk[p:p+na].split(b"\0")[0].decode('latin1','replace')
        p+=na; p=(p+3)&~3
        val=structblk[p:p+ln]; p+=ln; p=(p+3)&~3
        if pname in ('reg','linux,usable-memory','device_type','#address-cells','#size-cells'):
            print("  PROP",pname,"len",ln,"val",val.hex(' ')[:100])
    elif tag==4: # NOP
        pass
    elif tag==9: # END
        break
    else:
        print("unknown tag",tag,"at",p); break
