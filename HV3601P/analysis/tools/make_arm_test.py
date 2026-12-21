#!/usr/bin/env python3
"""Sinh ELF ARM32 test: write(1,"RUN\\n",4) roi exit(42)."""
import struct, sys

def mov(rd, imm):
    return 0xE3A00000 | (rd << 12) | (imm & 0xFF)

def addpc(rd, off):
    return 0xE28F0000 | (rd << 12) | (off & 0xFF)

def svc(n):
    return 0xEF000000 | n

code_off = 0x80
# write(1, msg, 4) ; exit(42)
seq = [
    mov(0, 1),        # fd=1
    addpc(1, 0),      # buf  (patched)
    mov(2, 4),        # len
    mov(7, 4),        # __NR_write
    svc(0),
    mov(0, 42),
    mov(7, 1),        # __NR_exit
    svc(0),
]
stroff = code_off + 4 * len(seq)
seq[1] = addpc(1, stroff - (code_off + 4 * 1 + 8))
body = b"".join(struct.pack("<I", w) for w in seq) + b"RUN\n"
total = stroff + 4
base = 0x10000
e_ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
ehdr = struct.pack("<16sHHIIIIIHHHHHH", e_ident, 2, 40, 1, base + code_off, 52, 0,
                   0x05000200, 52, 32, 1, 0, 0, 0)
phdr = struct.pack("<IIIIIIII", 1, 0, base, base, total, total, 5, 0x1000)
head = ehdr + phdr
head += b"\x00" * (code_off - len(head))
data = head + body
open(sys.argv[1], "wb").write(data)
print("wrote %s (%d bytes)" % (sys.argv[1], len(data)))
print("ESC=" + "".join("\\%03o" % b for b in data))
