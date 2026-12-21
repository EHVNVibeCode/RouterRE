#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""diag_mtd11.py - ELF chan doan tung buoc doc /dev/mem qua syscall.

Exit code:
  0  = open + lseek + read + doc rnode + doc slot11 deu OK
  1  = open /dev/mem that bai
  2  = lseek tra ve khac offset
  3  = read 4 byte that bai
  4  = lseek/read ret KHONG phai so duong (in kem ma am qua 128+errno)
  5  = rnode doc ra khong phai con tro kernel (0xc0000000..0xcfffffff)
  6  = slot[11] khong phai con tro kernel
"""
import struct
import sys

sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
import make_mtd11_patch as m

BASE = m.BASE
CODE_OFF = m.CODE_OFF


def build():
    c = b"/dev/mem\x00"
    seq = []
    labels = {}
    pending = []

    def emit(w):
        seq.append(w)

    def label(n):
        labels[n] = len(seq)

    def br(cond, name):
        pending.append((len(seq), cond, name))
        seq.append(0)

    def fail_lsl(n):
        # nhay toi handler E<n>
        br(0xE, 'E%d' % n)

    path_idx = len(seq)
    emit(0)
    emit(0)
    emit(m.mov_imm(1, 2))
    emit(m.mov_imm(2, 0))
    emit(m.mov_imm(7, 5))
    emit(m.svc())
    emit(m.mov_reg(4, 0))
    emit(m.cmp_imm(4, 0))
    br(0xB, 'E1')
    emit(0xE24DD010)                    # sub sp, sp, #16

    # lseek(fd, IDR, 0)
    emit(m.mov_reg(0, 4))
    seq.extend(m.load_addr(1, m.IDR_PHYS))
    emit(m.mov_imm(2, 0))
    emit(m.mov_imm(7, 19))
    emit(m.svc())
    emit(m.mov_reg(6, 0))
    seq.extend(m.load_addr(2, m.IDR_PHYS))
    emit(m.cmp_reg(6, 2))
    br(0x1, 'E2')

    # read(fd, sp, 8)
    emit(m.mov_reg(0, 4))
    emit(m.mov_reg(1, 13))
    emit(m.mov_imm(2, 8))
    emit(m.mov_imm(7, 3))
    emit(m.svc())
    emit(m.mov_reg(6, 0))
    emit(m.cmp_imm(6, 8))
    br(0x1, 'E3')

    # rnode = [sp+4]
    emit(m.ldr_imm(5, 13, 4))
    seq.extend(m.load_addr(2, 0xC0000000))
    emit(m.cmp_reg(5, 2))
    br(0xB, 'E5')                       # rnode < 0xc0000000
    seq.extend(m.load_addr(2, 0xD0000000))
    emit(m.cmp_reg(5, 2))
    br(0xA, 'E5')                       # rnode >= 0xd0000000

    # doc slot[11] = *(u32*)(rnode - 0x80000000 + 0x34)
    emit(m.movw(9, 0))
    emit(m.movt(9, 0x8000))
    emit(m.sub_reg(6, 5, 9))
    emit(m.add_imm(6, 6, 0x34))
    emit(m.mov_reg(0, 4))
    emit(m.mov_reg(1, 6))
    emit(m.mov_imm(2, 0))
    emit(m.mov_imm(7, 19))
    emit(m.svc())
    emit(m.mov_reg(0, 4))
    emit(m.mov_reg(1, 13))
    emit(m.mov_imm(2, 4))
    emit(m.mov_imm(7, 3))
    emit(m.svc())
    emit(m.cmp_imm(0, 4))
    br(0x1, 'E3')
    emit(m.ldr_imm(5, 13, 0))
    seq.extend(m.load_addr(2, 0xC0000000))
    emit(m.cmp_reg(5, 2))
    br(0xB, 'E6')
    seq.extend(m.load_addr(2, 0xD0000000))
    emit(m.cmp_reg(5, 2))
    br(0xA, 'E6')

    emit(m.mov_imm(5, 0))
    br(0xE, 'done')

    for n in (1, 2, 3, 5, 6):
        label('E%d' % n)
        emit(m.mov_imm(5, n))
        br(0xE, 'done')

    label('done')
    emit(m.mov_reg(0, 4))
    emit(m.mov_imm(7, 6))
    emit(m.svc())
    emit(m.mov_reg(0, 5))
    emit(m.mov_imm(7, 1))
    emit(m.svc())

    code_start = BASE + CODE_OFF
    for idx, cond, name in pending:
        seq[idx] = m.branch(cond, code_start + 4 * labels[name], code_start + 4 * idx)

    path_off = CODE_OFF + 4 * len(seq)
    path_addr = BASE + path_off
    total = path_off + len(c)
    seq[path_idx] = m.movw(0, path_addr & 0xFFFF)
    seq[path_idx + 1] = m.movt(0, (path_addr >> 16) & 0xFFFF)

    body = b"".join(struct.pack("<I", w) for w in seq)
    e_ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
    ehdr = struct.pack("<16sHHIIIIIHHHHHH", e_ident, 2, 40, 1, code_start,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack("<IIIIIIII", 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b"\x00" * (CODE_OFF - len(head))
    return head + body + c


if __name__ == '__main__':
    out = sys.argv[1]
    elf = build()
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes)' % (out, len(elf)))
