#!/usr/bin/env python3
"""Inspect a MIPS BE ET_REL .ko: header, sections, key symbols, modinfo."""
import struct, sys, re

p = sys.argv[1]
d = open(p, "rb").read()
print("file", p, "size", len(d))
print("class", d[4], "data", d[5], "machine", struct.unpack_from(">H", d, 18)[0],
      "type", struct.unpack_from(">H", d, 16)[0],
      "flags", hex(struct.unpack_from(">I", d, 36)[0]))

shoff = struct.unpack_from(">I", d, 32)[0]
shent = struct.unpack_from(">H", d, 46)[0]
shnum = struct.unpack_from(">H", d, 48)[0]
shstr = struct.unpack_from(">H", d, 50)[0]
secs = []
for i in range(shnum):
    o = shoff + i * shent
    vals = struct.unpack_from(">IIIIIIIIII", d, o)
    secs.append(vals)
st = secs[shstr]
names = d[st[4]:st[4]+st[5]]
def nm(x):
    return names[x:names.find(b"\0", x)].decode("ascii", "replace")

for i, s in enumerate(secs):
    print("sec", i, nm(s[0]), "type", hex(s[1]), "flags", hex(s[2]), "off", hex(s[4]), "size", hex(s[5]))

for s in secs:
    if s[1] == 2:  # symtab
        strs = secs[s[6]]
        sd = d[strs[4]:strs[4]+strs[5]]
        for i in range(s[5] // s[9]):
            o = s[4] + i * s[9]
            no, val, size, info, other, shndx = struct.unpack_from(">IIIBBH", d, o)
            n = sd[no:sd.find(b"\0", no)].decode("ascii", "replace")
            if n in ("__this_module", "init_module", "mtd_add_init", "vermagic_str", "license_str"):
                print("sym", n, "value", hex(val), "size", size, "shndx", shndx)

for s in secs:
    if nm(s[0]) == ".modinfo":
        print("modinfo:", repr(d[s[4]:s[4]+s[5]]))
    if nm(s[0]) == ".rel.gnu.linkonce.this_module":
        rels = []
        for i in range(s[5] // 8):
            ro, ri = struct.unpack_from(">II", d, s[4]+i*8)
            rels.append((hex(ro), ri >> 8, ri & 0xff))
        print("this_module relocs:", rels)
