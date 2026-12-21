r"""Tach OOB khoi dump NAND de thu anh flash 128MB that."""
import os

SRC = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_V9_V9.0.0P1N6_MESHADCA_CLOUD.BIN"
DST = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_main128.bin"
OOB = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_P1N6_oob4m.bin"

PAGE = 2048
SPARE = 64
TOTAL = PAGE + SPARE
size = os.path.getsize(SRC)
pages = size // TOTAL
print("src size=%d (0x%x) pages=%d remainder=%d" % (size,size,pages,size%TOTAL))

with open(SRC,"rb") as f, open(DST,"wb") as fm, open(OOB,"wb") as fo:
    for p in range(pages):
        d=f.read(TOTAL)
        if len(d)<TOTAL: break
        fm.write(d[:PAGE])
        fo.write(d[PAGE:])
print("wrote main=%d (0x%x) oob=%d" % (os.path.getsize(DST),os.path.getsize(DST),os.path.getsize(OOB)))
