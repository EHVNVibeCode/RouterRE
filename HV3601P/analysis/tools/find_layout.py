import os, hashlib, sys

base = r'Z:\VMShare\Router'
live = os.path.join(base, 'router_live')
img_path = os.path.join(base, 'HV3601P_V9_2_0P3_VN1.bin')

img = open(img_path, 'rb').read()
print('image size: %d (0x%x)' % (len(img), len(img)))

names = ['mtd1_bootloader', 'mtd2_tag', 'mtd3_wifi', 'mtd4_usercfg', 'mtd5_defcfg',
         'mtd6_kernel1', 'mtd7_kernel2', 'mtd8_rootfs', 'mtd9_cuInformbin',
         'mtd10_cuInformconf', 'mtd11_other']

for n in names:
    p = os.path.join(live, n + '.bin')
    if not os.path.exists(p):
        print('%-22s MISSING %s' % (n, p))
        continue
    d = open(p, 'rb').read()
    probe = d[:4096]
    # tim probe trong image (chi tim o cac vi tri can 0x20000)
    found = -1
    start = 0
    while True:
        i = img.find(probe, start)
        if i < 0:
            break
        found = i
        break
    print('%-22s size=0x%-8x first4k@0x%x' % (n, len(d), found))
