r"""Tim DTS / partition table trong kernel cua 2 dump."""
import struct, re

DUMPS = {
    "OLD_c18": (r"Z:\VMShare\Router\H196A\backups/firmware/H196A_c18_full_128m_flash.bin", 0x700020),
    "NEW_P1N6": (r"Z:\VMShare\Router\H196A\backups/firmware/H196A_V9_V9.0.0P1N6_MESHADCA_CLOUD.BIN", 0x738020),
}

PART_WORDS = [b"usercfg", b"defcfg", b"rootfs", b"kernel1", b"kernel2",
              b"other", b"Bootloader", b"tag", b"wifi", b"mtdparts",
              b"zx_ponreg", b"phy_partition", b"nxp", b"denali"]

for label,(path,off) in DUMPS.items():
    print("="*80)
    print(label, "kernel uImage @", hex(off))
    with open(path,"rb") as f:
        f.seek(off)
        hdr=f.read(64)
    magic,hcrc,ts,dsz,load,ep,dcrc = struct.unpack(">7I",hdr[:28])
    os,arch,typ,comp = hdr[28:32]
    name=hdr[32:64].split(b"\0")[0]
    print("  magic=%08x dsz=%d (0x%x) load=%08x name=%r comp=%d" %
          (magic,dsz,dsz,load,name,comp))
    with open(path,"rb") as f:
        f.seek(off+64)
        img=f.read(min(dsz, 8*1024*1024))
    print("  image len",len(img))
    for w in PART_WORDS:
        hits=[m.start() for m in re.finditer(re.escape(w),img)]
        if hits:
            print("  %-16s %4d hits first: %s" % (w.decode('latin1'),len(hits),
                  " ".join(hex(h) for h in hits[:12])))
    # strings around "usercfg"
    for w in (b"usercfg",b"rootfs",b"other"):
        i=img.find(w)
        if i>=0:
            s=max(0,i-80); e=min(len(img),i+200)
            print("  ctx %s @%x: %r" % (w.decode(),i,img[s:e]))
