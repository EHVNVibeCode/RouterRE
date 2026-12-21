#!/usr/bin/env python3
import binascii
import zlib
d = open(r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin", "rb").read()
TARGET_A = bytes.fromhex("abe0a2e0")  # se thay bang gia tri dung
# gia tri doc duoc: ab a2 e0 ae -> LE u32 = 0xAEE0A2AB
# doc la byte sequence de so sanh truc tiep
targA = bytes.fromhex("aba2e0ae")
targB = bytes.fromhex("b50f5f76")
print('targetA', targA.hex(), 'targetB', targB.hex())


def variants(data, label):
    out = {}
    out['zlib'] = zlib.crc32(data) & 0xFFFFFFFF
    out['binascii'] = binascii.crc32(data) & 0xFFFFFFFF
    return out


regions = {
    'A_fw_0x700000_0x1960000': (0x700000, 0x1960000),
    'A_fw_0x700000_0x1960100': (0x700000, 0x1960100),
    'A_kernel_rootfs': (0x700020, 0x1960000),
    'A_rootfs_0xA20000_0xB60000': (0xA20000, 0xB60000),
    'A_rootfs_0xA20000_0x1960000': (0xA20000, 0x1960000),
    'B_fw_0x2000000_0x3260000': (0x2000000, 0x3260000),
    'B_rootfs_0x2320000_0x3260000': (0x2320000, 0x3260000),
}
for name, (s, e) in regions.items():
    data = d[s:e]
    c = zlib.crc32(data) & 0xFFFFFFFF
    print('%-35s len=%#x crc=%08x bytes=%s' % (name, len(data), c, c.to_bytes(4, 'little').hex()))
