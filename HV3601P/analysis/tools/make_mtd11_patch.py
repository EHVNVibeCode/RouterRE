#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_mtd11_patch.py - ELF ARM32 tu dong mo rong partition 'other' (mtd11).

Co che (kernel 4.1.25 cua HV3601P V9.2):
  mtd_idr @ 0xc06a6a68  (BSS, dia chi co dinh)
  idr_rt.rnode @ +0x04  -> phys = rnode - 0x80000000
  radix node slots[] bat dau tai node+0x08, slot[i] = node+0x08+4*i
  mtd_info cua mtd11 = slot[11]
  mtd_info.size @ +0x08 (u64, chi dung 32 bit thap)

ELF se:
  1. doc rnode, tinh dia chi slot[11], doc mtd_info VA
  2. kiem tra size hien tai == 0x00200000 (neu khac -> exit 5, khong ghi)
  3. ghi 0x02C00000 (44 MiB) vao mtd_info.size
  4. exit(0) neu ghi thanh cong

Ma loi:
  1 open /dev/mem that bai
  2 doc con tro rnode that bai
  3 doc con tro mtd_info that bai
  4 doc mtd_info.size that bai
  5 size hien tai != 0x00200000 (khong ghi)
  6 write that bai
  7 erasesize != 0x20000 (sai mtd_info)
  8 writesize != 0x800 (sai mtd_info)
  9 index != 11 (sai mtd_info)

Dung:
  python make_mtd11_patch.py out.elf [new_size_hex]
"""
import os
import struct
import sys

BASE = 0x10000
CODE_OFF = 0x80

IDR = int(os.environ.get('MTD_IDR', '0xC06A6A68'), 0)
IDR_PHYS = IDR - 0x80000000
RNODE_OFF = 4
SLOT_OFF = 0x08
SLOT_INDEX = 11
DIRECT_MAP = 0x80000000
OLD_SIZE = 0x00200000
NEW_SIZE = 0x02C00000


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


def sub_reg(rd, rn, rm):
    return 0xE0400000 | (rn << 16) | (rd << 12) | rm


def add_imm(rd, rn, imm):
    assert 0 <= imm <= 0xFFF, imm
    return 0xE2800000 | (rn << 16) | (rd << 12) | imm


def ldr_imm(rd, rn, imm=0):
    assert 0 <= imm <= 0xFFF, imm
    return 0xE5900000 | (rn << 16) | (rd << 12) | imm


def str_imm(rd, rn, imm=0):
    assert 0 <= imm <= 0xFFF, imm
    return 0xE5800000 | (rn << 16) | (rd << 12) | imm


def cmp_reg(rn, rm):
    return 0xE1500000 | (rn << 16) | rm


def cmp_imm(rn, imm):
    assert 0 <= imm <= 0xFF, imm
    return 0xE3500000 | (rn << 16) | (imm & 0xFF)


def svc(n=0):
    return 0xEF000000 | n


def branch(cond, target, addr):
    disp = (target - (addr + 8)) >> 2
    assert -(1 << 23) <= disp < (1 << 23), disp
    return (cond << 28) | 0x0A000000 | (disp & 0xFFFFFF)


def build(new_size):
    c = b"/dev/mem\x00"

    code_start = BASE + CODE_OFF
    seq = []
    labels = {}
    pending = []

    def emit(w):
        seq.append(w)

    def label(name):
        labels[name] = len(seq)

    def br(cond, name):
        pending.append((len(seq), cond, name))
        seq.append(0)

    def fail(cond, code):
        """Neu dieu kien dung -> nhay toi handler loi `code`."""
        br(cond, 'E%d' % code)

    # r9 = 0x80000000
    emit(movw(9, 0))
    emit(movt(9, 0x8000))

    # fd = open("/dev/mem", O_RDWR)  ; path duoc patch sau
    path_idx = len(seq)
    emit(movw(0, 0))
    emit(movt(0, 0))
    emit(mov_imm(1, 2))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 5))
    emit(svc())
    emit(mov_reg(4, 0))
    emit(cmp_imm(4, 0))
    fail(0xB, 1)                      # blt E1 (fd < 0)

    # buffer 16 byte tren stack
    emit(0xE24DD010)                  # sub sp, sp, #16

    # ---- doc rnode = *(u32*)(IDR + 4) ----
    emit(mov_reg(0, 4))
    seq.extend(load_addr(1, IDR_PHYS + RNODE_OFF))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))              # lseek
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))               # read
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 2)                      # bne E2
    emit(ldr_imm(5, 13, 0))           # r5 = rnode VA
    emit(sub_reg(6, 5, 9))            # r6 = node phys
    emit(add_imm(6, 6, SLOT_OFF + 4 * SLOT_INDEX))

    # ---- doc mtd = *(u32*)(node + 8 + 4*11) ----
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 6))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 3)                      # bne E3
    emit(ldr_imm(5, 13, 0))           # r5 = mtd_info VA
    emit(sub_reg(8, 5, 9))            # r8 = mtd phys
    emit(add_imm(8, 8, 0x08))         # + size

    # ---- doc size va kiem tra == OLD_SIZE ----
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 8))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 4)                      # bne E4
    emit(ldr_imm(3, 13, 0))
    emit(movw(2, OLD_SIZE & 0xFFFF))
    emit(movt(2, (OLD_SIZE >> 16) & 0xFFFF))
    emit(cmp_reg(3, 2))
    fail(0x1, 5)                      # bne E5

    # ---- kiem tra erasesize (+0x10) == 0x20000 ----
    emit(mov_reg(0, 4))
    emit(add_imm(1, 8, 0x08))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 7)
    emit(ldr_imm(3, 13, 0))
    emit(movw(2, 0x0000))
    emit(movt(2, 0x0002))
    emit(cmp_reg(3, 2))
    fail(0x1, 7)

    # ---- kiem tra writesize (+0x14) == 0x800 ----
    emit(mov_reg(0, 4))
    emit(add_imm(1, 8, 0x0C))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 8)
    emit(ldr_imm(3, 13, 0))
    emit(movw(2, 0x0800))
    emit(movt(2, 0x0000))
    emit(cmp_reg(3, 2))
    fail(0x1, 8)

    # ---- kiem tra index (+0x3c) == 11 ----
    emit(mov_reg(0, 4))
    emit(add_imm(1, 8, 0x34))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 3))
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 9)
    emit(ldr_imm(3, 13, 0))
    emit(mov_imm(2, 11))
    emit(cmp_reg(3, 2))
    fail(0x1, 9)

    # ---- ghi size moi ----
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 8))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 19))
    emit(svc())
    emit(movw(1, new_size & 0xFFFF))
    emit(movt(1, (new_size >> 16) & 0xFFFF))
    emit(str_imm(1, 13, 0))
    emit(mov_reg(0, 4))
    emit(mov_reg(1, 13))
    emit(mov_imm(2, 4))
    emit(mov_imm(7, 4))               # write
    emit(svc())
    emit(cmp_imm(0, 4))
    fail(0x1, 6)                      # bne E6
    emit(mov_imm(5, 0))               # r5 = 0 (thanh cong)
    br(0xE, 'done')

    # ---- cac handler loi ----
    for code in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        label('E%d' % code)
        emit(mov_imm(5, code & 0xFF))
        br(0xE, 'done')

    label('done')
    emit(mov_reg(0, 4))
    emit(mov_imm(7, 6))               # close
    emit(svc())
    emit(mov_reg(0, 5))
    emit(mov_imm(7, 1))               # exit
    emit(svc())

    # resolve branches
    for idx, cond, name in pending:
        seq[idx] = branch(cond, code_start + 4 * labels[name], code_start + 4 * idx)

    # dat chuoi path ngay sau code
    path_off = CODE_OFF + 4 * len(seq)
    path_addr = BASE + path_off
    total = path_off + len(c)
    seq[path_idx] = movw(0, path_addr & 0xFFFF)
    seq[path_idx + 1] = movt(0, (path_addr >> 16) & 0xFFFF)

    body = b"".join(struct.pack("<I", w) for w in seq)
    blob = body + c

    e_ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
    ehdr = struct.pack("<16sHHIIIIIHHHHHH", e_ident, 2, 40, 1, code_start,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack("<IIIIIIII", 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b"\x00" * (CODE_OFF - len(head))
    return head + blob


if __name__ == "__main__":
    out = sys.argv[1]
    new_size = int(sys.argv[2], 0) if len(sys.argv) > 2 else NEW_SIZE
    elf = build(new_size)
    open(out, "wb").write(elf)
    print("wrote %s (%d bytes) new_size=0x%X" % (out, len(elf), new_size))
