import os, sys

base = r'Z:\VMShare\Router'
files = [
    'HV3601P_V9_2_0P3_VN1.bin',
    'HV3601P_V9_2_0P3_VN1_mod.bin',
    'HV3601P_V93_P1.BIN',
    'HV3601P_ZTEGQ5H35125.BIN',
    'hv3601v93_ZTEG12345678.BIN',
    'hv3601p backup.bin',
    'FW_H3601P_Brazill_P3.bin',
    'fw_vtel_hv3601p_v9.3p2.bin',
    'HV3601P_ZTEGQ5H35125.BIN.data',
    'hv3601v93_ZTEG12345678.BIN.d2144',
]

EB = 0x20000
for f in files:
    p = os.path.join(base, f)
    if not os.path.exists(p):
        print('%-40s MISSING' % f)
        continue
    d = open(p, 'rb').read()
    n = len(d)
    # dem so node JFFS2 hop le (magic 0x1985, type 0x8001/0x8002) tren luoi 4 byte
    hits = 0
    first = -1
    last = -1
    for off in range(0, n - 68, 4):
        if d[off] == 0x85 and d[off+1] == 0x19:
            t = d[off+2] | (d[off+3] << 8)
            if t in (0x8001, 0x8002, 0x2003, 0x2004, 0x6000, 0xE001, 0xE002):
                hits += 1
                if first < 0:
                    first = off
                last = off
    print('%-40s size=0x%-9x jffs2_nodes=%-7d first=0x%-9x last=0x%x' % (f, n, hits, first, last))
