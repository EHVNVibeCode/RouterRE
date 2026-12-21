r"""Xem tag partition va toan bo chuoi DTB."""
import re, struct

d=open(r"H196A\backups/firmware/H196A_P1N6_main128.bin","rb").read()

print("=== tag region 0x100000..0x110000 ===")
tag=d[0x100000:0x110000]
for s in re.findall(rb'[\x20-\x7e]{4,}',tag):
    print("  ",repr(s.decode('latin1')))
print("HEX head:",tag[:128].hex(' '))

print("\n=== DTB all strings @ 0x9f7ba0 ===")
off=0x9f7ba0
magic,tot,odt,ost,omem,orsv=struct.unpack(">6I",d[off:off+24])
print("tot=%d odt=%x ost=%x" % (tot,odt,ost))
strs=d[off+ost:off+tot]
for s in re.findall(rb'[\x20-\x7e]{3,}',strs):
    print("  ",repr(s.decode('latin1')))
