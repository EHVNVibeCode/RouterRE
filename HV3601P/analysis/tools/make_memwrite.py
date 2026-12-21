#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_memwrite.py - sinh ELF ARM32 ghi 4 byte vao /dev/mem (test quyen ghi).

Dung:
  python make_memwrite.py out.elf <src> <phys_addr> <value32>

Vi du (ghi lai dung gia tri dang co, an toan):
  python make_memwrite.py mw.elf /dev/mem 0x40696DDC 0xcccccccc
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


def build(src, addr, value):
    s = src.encode() + b'\x00'
    s = s + b'\x00' * ((4 - len(s) % 4) % 4)

    seq = []
    body = []
    # will be assembled twice to compute data offsets (length independent of addr)

    def gen(path_addr, val_addr):
        q = []
        # fd = open(src, O_RDWR)
        q += load_addr(0, path_addr)
        q.append(mov_imm(1, 2))
        q.append(mov_imm(2, 0))
        q.append(mov_imm(7, 5))
        q.append(svc())
        q.append(mov_reg(4, 0))
        # lseek(fd, addr, SEEK_SET)
        q.append(mov_reg(0, 4))
        q += load_addr(1, addr)
        q.append(mov_imm(2, 0))
        q.append(mov_imm(7, 19))
        q.append(svc())
        # write(fd, &value, 4)
        q.append(mov_reg(0, 4))
        q += load_addr(1, val_addr)
        q.append(mov_imm(2, 4))
        q.append(mov_imm(7, 4))
        q.append(svc())
        q.append(mov_reg(5, 0))      # r5 = write() result
        # close(fd)
        q.append(mov_reg(0, 4))
        q.append(mov_imm(7, 6))
        q.append(svc())
        # exit(r5)
        q.append(mov_reg(0, 5))
        q.append(mov_imm(7, 1))
        q.append(svc())
        return q

    n = len(gen(0, 0))
    path_off = CODE_OFF + 4 * n
    val_off = (path_off + len(s) + 3) & ~3
    total = val_off + 4

    path_a = BASE + path_off
    val_a = BASE + val_off
    seq = gen(path_a, val_a)

    blob = bytearray()
    blob += b''.join(struct.pack('<I', w) for w in seq)
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += s
    blob += b'\x00' * (val_off - (path_off + len(s)))
    blob += struct.pack('<I', value & 0xFFFFFFFF)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob)


if __name__ == '__main__':
    out = sys.argv[1]
    src = sys.argv[2]
    addr = int(sys.argv[3], 0)
    value = int(sys.argv[4], 0)
    elf = build(src, addr, value)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) src=%s addr=0x%X value=0x%08X'
          % (out, len(elf), src, addr, value))
