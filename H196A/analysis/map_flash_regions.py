r"""Lap ban do vung co du lieu (khong phai FF) trong flash dump."""
import os

FILES = [
    ("OLD_c18", r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"),
    ("NEW_P1N6", r"Z:\VMShare\Router\H196A\backups/firmware/H196A_V9_V9.0.0P1N6_MESHADCA_CLOUD.BIN"),
]
CHUNK = 0x10000  # 64KB

for label,path in FILES:
    print("="*80)
    print(label)
    size=os.path.getsize(path)
    main=min(size,0x08000000)
    with open(path,"rb") as f:
        prev=None; start=None
        for off in range(0,main,CHUNK):
            f.seek(off)
            b=f.read(CHUNK)
            nonempty = any(x!=0xff for x in b)
            if nonempty and start is None:
                start=off
            elif not nonempty and start is not None:
                print("  DATA %08x .. %08x  (len %d / %d chunks)" % (start,off,(off-start)//CHUNK,(off-start)//0x100000))
                start=None
        if start is not None:
            print("  DATA %08x .. %08x" % (start,main))
