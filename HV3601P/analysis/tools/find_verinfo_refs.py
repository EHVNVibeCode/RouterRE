import struct, zlib, os, sys

OUT = r"Z:\VMShare\Router\analysis\out"
K = os.path.join(OUT, "kernel_vmlinux.bin")
BASE = 0xC0008000

data = open(K, "rb").read()
print("kernel size", len(data), hex(len(data)))

strings = [b"versionstates", b"Version Information", b"curverIsBad", b"backverIsBad",
           b"maxversionum", b"cspversionheader", b"curverphyaddr", b"backverphyaddr",
           b"curverheaderaddr", b"backverheaderaddr", b"curverSerialNumber",
           b"IsCurrentVersion", b"curversignsize", b"curFirmwareForm",
           b"curUpgradeKey1", b"curUpgradeKey2", b"curverBootStartPhyAddr",
           b"curverheader_lowstart", b"othersoftVersion", b"versionopenorclose"]

for s in strings:
    idxs = []
    start = 0
    while True:
        i = data.find(s, start)
        if i < 0: break
        idxs.append(i)
        start = i + 1
    print(f"{s.decode():28s} count={len(idxs)} offsets={[hex(x) for x in idxs]} vaddrs={[hex(x+BASE) for x in idxs]}")
    for i in idxs:
        va = i + BASE
        pat = struct.pack("<I", va)
        refs = []
        st = 0
        while True:
            j = data.find(pat, st)
            if j < 0: break
            refs.append(j)
            st = j + 1
        print(f"    ptr {hex(va)} -> little-endian occurrences at {[hex(r) for r in refs]}")
    print()
