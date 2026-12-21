r"""Phan tich cau truc 2 full flash dump va U-Boot patch."""
import struct
import hashlib
import os

OLD = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin"       # 128MB, U-Boot 96M
NEW = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_V9_V9.0.0P1N6_MESHADCA_CLOUD.BIN"  # 132MB = 128M+4M OOB, U-Boot 128M
UB  = r"Z:\VMShare\Router\H196A\backups/firmware/H196A_UBOOT_c18_unlocked.bin"
MAIN = 0x08000000  # 128MB

PATTERNS = {
    "uImage":   bytes.fromhex("27051956"),
    "JFFS2_1":  bytes.fromhex("851901e0"),
    "JFFS2_2":  bytes.fromhex("851902e0"),
    "VER99":    bytes.fromhex("999999994444444455555555aaaaaaaa"),
    "128s":     b"128s",
    "96s":      b"96s",
}

def find_all(data, pat, limit=200):
    out=[]; i=data.find(pat)
    while i!=-1 and len(out)<limit:
        out.append(i); i=data.find(pat,i+1)
    return out

def map_file(path, read_len=None):
    print("="*80)
    print(path)
    f=open(path,"rb")
    data=f.read(read_len) if read_len else f.read()
    f.close()
    print("len",len(data),hex(len(data)))
    for name,pat in PATTERNS.items():
        offs=find_all(data,pat)
        if offs:
            print("  %-10s %6d  first: %s" % (name,len(offs)," ".join(hex(o) for o in offs[:20])))
    return data

old = map_file(OLD)
new = map_file(NEW, MAIN)

# Version headers: search "V9." strings
for label,data in (("OLD",old),("NEW",new)):
    print("\n--- %s version strings ---" % label)
    hits=[]
    i=data.find(b"V9.")
    while i!=-1 and len(hits)<40:
        s=data[i:i+40].split(b"\x00")[0]
        try: txt=s.decode("ascii","ignore")
        except: txt=""
        if len(txt)>4: hits.append((i,txt))
        i=data.find(b"V9.",i+1)
    for o,t in hits[:30]: print(" ",hex(o),repr(t))

# Compare regions between old and new at 128MB main
print("\n--- compare OLD vs NEW (first 128MB) ---")
d=[i for i in range(MAIN) if old[i]!=new[i]]
print("diff byte count:",len(d))
if d:
    # cluster contiguous
    clusters=[]; s=d[0]; p=d[0]
    for x in d[1:]:
        if x-p>0x1000:
            clusters.append((s,p)); s=x
        p=x
    clusters.append((s,p))
    print("clusters (>4KB gap):",len(clusters))
    for a,b in clusters[:40]:
        print("  %08x..%08x len=%d" % (a,b,b-a+1))

# Content of free region in both
for label,data in (("OLD",old),("NEW",new)):
    print("\n--- %s region 0x06000000..0x08000000 ---" % label)
    for off in range(0x06000000,0x08000000,0x01000000):
        chunk=data[off:off+64]
        nff=chunk.count(0xff)
        print("  %08x ff=%d/64 head=%s" % (off,nff,chunk[:16].hex(' ')))
