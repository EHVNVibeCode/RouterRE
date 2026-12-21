#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_addpart.py - sinh ELF ARM32 tao MTD partition luc runtime.

Dung ioctl BLKPG (BLKPG_ADD_PARTITION) tren /dev/mtd0 (master).
Kernel 4.1 mtdchar ho tro viec nay; khong can sua bootargs/mtdparts.

Dung:
  python make_addpart.py out.elf <start_hex> <length_hex> [ten] [dev]
Vi du:
  python make_addpart.py addpart.elf 0x4B00000 0x3500000 data
"""
import struct
import sys

BASE = 0x10000
CODE_OFF = 0x80
BLKPG = 0x1269                    # _IO(0x12, 105)
BLKPG_ADD_PARTITION = 1
DEVNAMELTH = 64
VOLNAMELTH = 64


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


def gen(path_addr, arg_addr, part_addr):
    seq = []
    seq += load_addr(0, path_addr)
    seq.append(mov_imm(1, 2))          # O_RDWR
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, 5))          # __NR_open
    seq.append(svc())
    seq.append(mov_reg(4, 0))          # r4 = fd

    seq.append(mov_reg(0, 4))
    seq += load_addr(1, BLKPG)
    seq += load_addr(2, arg_addr)
    seq.append(mov_imm(7, 54))         # __NR_ioctl
    seq.append(svc())
    seq.append(mov_reg(5, 0))          # r5 = ret

    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 6))          # __NR_close
    seq.append(svc())
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, 1))          # __NR_exit
    seq.append(svc())
    return seq


def build(start, length, name, dev='/dev/mtd0', datalen=152):
    path = dev.encode() + b'\x00'
    n_instr = len(gen(0, 0, 0))
    path_off = CODE_OFF + 4 * n_instr
    arg_off = (path_off + len(path) + 7) & ~7
    part_off = arg_off + 16
    total = part_off + 152

    path_addr = BASE + path_off
    arg_addr = BASE + arg_off
    part_addr = BASE + part_off

    seq = gen(path_addr, arg_addr, part_addr)
    code = b''.join(struct.pack('<I', w) for w in seq)

    blob = bytearray()
    blob += code
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += path
    blob += b'\x00' * (arg_off - (path_off + len(path)))

    # struct blkpg_ioctl_arg { int op; int flags; int datalen; void *data; }
    blob += struct.pack('<iiiI', BLKPG_ADD_PARTITION, 0, datalen, part_addr)

    # struct blkpg_partition (size 152 tren ARM32)
    part = bytearray(152)
    struct.pack_into('<q', part, 0, start)
    struct.pack_into('<q', part, 8, length)
    struct.pack_into('<i', part, 16, 0)
    nm = name.encode()[:DEVNAMELTH - 1]
    part[20:20 + len(nm)] = nm
    # volname o 84..147, padding 148..151
    blob += bytes(part)

    assert len(blob) == total - CODE_OFF
    total = CODE_OFF + len(blob)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 5, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    start = int(sys.argv[2], 0)
    length = int(sys.argv[3], 0)
    name = sys.argv[4] if len(sys.argv) > 4 else 'data'
    dev = sys.argv[5] if len(sys.argv) > 5 else '/dev/mtd0'
    elf = build(start, length, name, dev)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) start=0x%X length=0x%X name=%s dev=%s'
          % (out, len(elf), start, length, name, dev))
