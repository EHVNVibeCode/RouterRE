r"""Trich va parse DTB tu kernel de tim partition NAND."""
import struct, re

MAIN = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_main128.bin"
d=open(MAIN,"rb").read()

for off in [0x9f7ba0,0x22f7ba0]:
    if d[off:off+4]!=bytes.fromhex("d00dfeed"):
        print("no dtb at",hex(off)); continue
    magic,tot,off_dt,off_st,off_mem,off_rsv = struct.unpack(">6I",d[off:off+24])
    print("="*70)
    print("DTB @ 0x%x tot=%d off_dt=0x%x off_st=0x%x" % (off,tot,off_dt,off_st))
    dtb=d[off:off+tot]
    open(r"Z:\VMShare\Router\H196A\dtb_%x.dtb"%off,"wb").write(dtb)
    # strings
    st=off+off_st
    strs=d[st:st+(tot-off_st)]
    # extract null-separated strings
    for s in re.findall(rb'[\x20-\x7e]{3,}',strs):
        t=s.decode('latin1')
        if any(k in t.lower() for k in ('part','mtd','nand','flash','root','kernel','other','user','def','wifi','tag','boot','spi')):
            print("   STR",repr(t))
