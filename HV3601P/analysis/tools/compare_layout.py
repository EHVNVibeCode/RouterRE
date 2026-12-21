import os

base = r'Z:\VMShare\Router'
img = open(os.path.join(base, 'HV3601P_V9_2_0P3_VN1.bin'), 'rb').read()

layout = [
    ('mtd1_Bootloader', 0x0),
    ('mtd2_tag', 0x100000),
    ('mtd3_wifi', 0x200000),
    ('mtd4_usercfg', 0x300000),
    ('mtd5_defcfg', 0x500000),
    ('mtd6_kernel1', 0x700000),
    ('mtd8_rootfs', 0xA60000),
    ('mtd9_cuInformbin', 0x1AA0000),
    ('mtd10_cuInformconf', 0x1FA0000),
    ('mtd11_other', 0x20A0000),
    ('mtd7_kernel2', 0x2500000),
]

for name, off in layout:
    p = os.path.join(base, 'router_live', name + '.bin')
    if not os.path.exists(p):
        print('%-22s no dump' % name)
        continue
    d = open(p, 'rb').read()
    seg = img[off:off + len(d)]
    n = min(len(d), len(seg))
    same = sum(1 for i in range(0, n, 512) if d[i:i+512] == seg[i:i+512])
    total = (n + 511) // 512
    print('%-22s @0x%-9x size=0x%-8x 512B-blocks match %d/%d (%.1f%%)' % (
        name, off, len(d), same, total, 100.0 * same / max(total, 1)))
    print('    img: %s' % seg[:24].hex())
    print('    live:%s' % d[:24].hex())
