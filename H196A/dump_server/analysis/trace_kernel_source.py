#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
ram = open(r"Z:\VMShare\Router\H196A\dump_server\kernelram.bin", "rb").read()
print("ram len", hex(len(ram)))

# correct file offset of strings: phys 0x40514C68 -> file 0x514C68
pat = ram[0x514C68:0x514C68 + 80]
print("pattern:", pat[:56])
i = d.find(pat[:48])
print("flash full match at", hex(i) if i >= 0 else None)

# search a distinctive chunk of RAM kernel code (phys 0x40008000 -> file 0x8000)
code = ram[0x8000:0x8080]
print("code:", code[:32].hex(" "))
for s, e, lbl in [(0x0, 0xA0000, "uboot"), (0x700000, 0xA20000, "kA"),
                  (0x2000000, 0x2320000, "kB"), (0x0, 0x08000000, "all")]:
    i = d[s:e].find(code[:32])
    print(lbl, "code at", hex(s + i) if i >= 0 else None)

# 'Linux version' in RAM
lv = ram.find(b"Linux version")
print("RAM Linux version at phys", hex(0x40000000 + lv), ram[lv:lv + 90])
