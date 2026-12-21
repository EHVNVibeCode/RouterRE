#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_memread.py - ELF ARM32 doc bo nho (kmem/mem) va ghi ra file.

Dung _llseek (syscall 140) de ho tro offset 64-bit.

  python make_memread.py out.elf <src> <addr_hex> <len> <dst>
Vi du:
  python make_memread.py mr.elf /dev/kmem 0xc0225b94 256 /tmp/func.bin
  python make_memread.py mr.elf /dev/mem  0x80225b94 256 /tmp/func.bin
"""
import struct
import sys

BASE = 0x10000
CODE_OFF = 0x80


def mov_imm(rd, imm):
    assert 0 <= imm <= 255, imm
    return 0xE3A00000 | (rd << 12) | (imm & 0xFF)


def mov_reg(rd, rm):
    return 0xE1A00000 | (rd << 12) | rm


def movw(rd, imm16):
    return 0xE3000000 | ((imm16 & 0xF000) << 4) | (rd << 12) | (imm16 & 0x0FFF)


def movt(rd, imm16):
    return 0xE3400000 | ((imm16 & 0xF000) << 4) | (rd << 12) | (imm16 & 0x0FFF)


def load_addr(rd, addr):
    return [movw(rd, addr & 0xFFFF), movt(rd, (addr >> 16) & 0xFFFF)]


def svc(n=0):
    return 0xEF000000 | n


def sub_sp(imm):
    return 0xE24DD000 | (imm & 0xFFF)


def add_sp(imm):
    return 0xE28DD000 | (imm & 0xFFF)


def str_sp(rd):
    return 0xE58D0000 | (rd << 12)


def gen(src_addr, dst_addr, buf_addr, res_addr, length):
    seq = []
    # fd = open(src, O_RDONLY)
    seq += load_addr(0, src_addr)
    seq.append(mov_imm(1, 0))
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, 5))
    seq.append(svc())
    seq.append(mov_reg(4, 0))

    # _llseek(fd, high, low, &res, SEEK_SET)
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(1, 0))
    seq += load_addr(2, 0)          # low 32-bit duoc patch ben duoi
    seq += load_addr(3, res_addr)
    seq.append(sub_sp(8))
    seq.append(mov_imm(5, 0))
    seq.append(str_sp(5))
    seq.append(mov_imm(7, 140))
    seq.append(svc())
    seq.append(add_sp(8))

    # read(fd, buf, length)
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, buf_addr)
    seq += load_addr(2, length)
    seq.append(mov_imm(7, 3))
    seq.append(svc())
    seq.append(mov_reg(5, 0))       # r5 = bytes read

    # fd2 = open(dst, O_WRONLY|O_CREAT|O_TRUNC, 0644)
    seq += load_addr(0, dst_addr)
    seq += load_addr(1, 0x241)
    seq += load_addr(2, 0x1A4)
    seq.append(mov_imm(7, 5))
    seq.append(svc())
    seq.append(mov_reg(6, 0))

    # write(fd2, buf, r5)
    seq.append(mov_reg(0, 6))
    seq += load_addr(1, buf_addr)
    seq.append(mov_reg(2, 5))
    seq.append(mov_imm(7, 4))
    seq.append(svc())

    seq.append(mov_reg(0, 6))
    seq.append(mov_imm(7, 6))
    seq.append(svc())
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 6))
    seq.append(svc())
    seq.append(mov_imm(0, 0))
    seq.append(mov_imm(7, 1))
    seq.append(svc())
    return seq


def build(src, addr, length, dst):
    s = src.encode() + b'\x00'
    d = dst.encode() + b'\x00'
    # tinh n_instr voi addr=0 (do dai khong doi)
    n_instr = len(gen(0, 0, 0, 0, length))
    src_off = CODE_OFF + 4 * n_instr
    dst_off = src_off + len(s)
    res_off = (dst_off + len(d) + 7) & ~7
    buf_off = res_off + 8
    total = buf_off + length

    src_a = BASE + src_off
    dst_a = BASE + dst_off
    res_a = BASE + res_off
    buf_a = BASE + buf_off

    seq = gen(src_a, dst_a, buf_a, res_a, length)
    # patch load_addr(2, addr) trong _llseek: tim cap movw/movt r2 ngay truoc load_addr r3
    # gen() da tao load_addr(2, 0) => 2 instruction; thay bang addr thuc
    patched = []
    i = 0
    while i < len(seq):
        w = seq[i]
        if (w & 0xFFF0F000) == 0xE3002000 and i + 1 < len(seq) and (seq[i + 1] & 0xFFF0F000) == 0xE3402000:
            # kiem tra day la cap duy nhat ngay sau mov r0,r4 va mov r1,#0
            if len(patched) >= 3 and patched[-1] == mov_imm(1, 0) and patched[-2] == mov_reg(0, 4):
                patched += load_addr(2, addr)
                i += 2
                continue
        patched.append(w)
        i += 1
    seq = patched

    code = b''.join(struct.pack('<I', w) for w in seq)
    if len(code) > src_off - CODE_OFF:
        raise SystemExit('code overflow')

    blob = bytearray()
    blob += code
    blob += b'\x00' * (src_off - (CODE_OFF + len(blob)))
    blob += s
    blob += d
    blob += b'\x00' * (res_off - (dst_off + len(d)))
    blob += b'\x00' * 8
    blob += b'\x00' * length
    total = CODE_OFF + len(blob)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob)


if __name__ == '__main__':
    if len(sys.argv) < 6:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    src = sys.argv[2]
    addr = int(sys.argv[3], 0)
    length = int(sys.argv[4], 0)
    dst = sys.argv[5]
    elf = build(src, addr, length, dst)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) src=%s addr=0x%X len=%d dst=%s'
          % (out, len(elf), src, addr, length, dst))
