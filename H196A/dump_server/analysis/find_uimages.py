#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
ram = open(r"Z:\VMShare\Router\H196A\dump_server\kernelram.bin", "rb").read()
magic = b"\x27\x05\x19\x56"
hits = []
i = 0
while True:
    i = d.find(magic, i)
    if i < 0: break
    hits.append(i); i += 1
print("uImage magics:", [hex(x) for x in hits])
for h in hits[:20]:
    import struct
    dsz = struct.unpack(">I", d[h + 12:h + 16])[0]
    load = struct.unpack(">I", d[h + 16:h + 20])[0]
    comp = d[h + 31]
    print("%08x dsz=%#x load=%#08x comp=%d" % (h, dsz, load, comp))

# Linux version in flash
i = d.find(b"Linux version")
print("flash Linux version at", hex(i) if i >= 0 else None)
if i >= 0:
    print(d[i:i + 100])
# RAM 0x40000000 vs flash 0x700060
print("ram[0:32]", ram[0:32].hex(" "))
print("flash 700000", d[0x700000:0x700020].hex(" "))
