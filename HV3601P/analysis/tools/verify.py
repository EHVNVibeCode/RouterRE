import os, gzip, hashlib
OUT = r"Z:\VMShare\Router\router_live"
parts = [(1,"Bootloader",0x100000),(2,"tag",0x100000),(3,"wifi",0x100000),
         (4,"usercfg",0x200000),(5,"defcfg",0x200000),(6,"kernel1",0x360000),
         (7,"kernel2",0x360000),(8,"rootfs",0x1040000),(9,"cuInformbin",0x500000),
         (10,"cuInformconf",0x100000),(11,"other",0x200000)]
ok = True
for i,n,e in parts:
    b = os.path.join(OUT, "mtd%d_%s.bin" % (i,n))
    g = os.path.join(OUT, "mtd%d_%s.gz" % (i,n))
    d = open(b,"rb").read()
    z = gzip.decompress(open(g,"rb").read())
    same = (d == z); good = same and len(d) == e; ok &= good
    print("mtd%-2d %-12s %9d/%9d gz==bin:%-5s %s" % (i,n,len(d),e,same,"OK" if good else "FAIL"))
print("ALL_OK" if ok else "PROBLEM")
