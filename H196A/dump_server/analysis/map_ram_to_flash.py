#!/usr/bin/env python3
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
ram = open(r"Z:\VMShare\Router\H196A\dump_server\kernelram.bin", "rb").read()
# RAM physical 0x40514C68 -> kernel virtual 0xC0514C68 -> offset in kernel image
img_off = 0xC0514C68 - 0xC0008000
flash = 0x700060 + img_off
print("img_off", hex(img_off), "flash guess", hex(flash))
for f in [flash, 0x714CC68, 0x750CCC8]:
    print(hex(f), d[f:f + 64])
# search whole flash for the exact string sequence found in RAM
pat = ram[0x514C68 - 0x40000000: 0x514C68 - 0x40000000 + 64]
print("pattern", pat)
i = 0
while True:
    i = d.find(pat, i)
    if i < 0: break
    print("FOUND at", hex(i)); i += 1
