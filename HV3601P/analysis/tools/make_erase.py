#!/usr/bin/env python3
"""
make_erase.py - sinh ELF ARM32 tinh goi ioctl(MEMERASE) tren mot MTD.

    python make_erase.py <out_elf> <device> <start_hex> <len_hex>

MEMERASE = _IOW('M', 2, struct erase_info_user) = 0x40084d02
"""
import sys, struct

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


def svc(n):
    return 0xEF000000 | n


NR_OPEN, NR_IOCTL, NR_CLOSE, NR_EXIT = 5, 54, 6, 1
MEMERASE = 0x40084D02


def build(dev, start, length):
    path = dev.encode() + b'\x00'
    n_est = 22
    path_off = CODE_OFF + 4 * n_est
    ei_off = (path_off + len(path) + 3) & ~3

    seq = []
    seq += load_addr(0, BASE + path_off)
    seq.append(mov_imm(1, 2))           # O_RDWR
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, NR_OPEN))
    seq.append(svc(0))
    seq.append(mov_reg(4, 0))           # r4 = fd
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, MEMERASE)
    seq += load_addr(2, BASE + ei_off)
    seq.append(mov_imm(7, NR_IOCTL))
    seq.append(svc(0))
    seq.append(mov_reg(5, 0))           # r5 = ret
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, NR_CLOSE))
    seq.append(svc(0))
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, NR_EXIT))
    seq.append(svc(0))

    # dieu chinh vi tri neu so lenh thuc te lon hon uoc luong
    real_path_off = CODE_OFF + 4 * len(seq)
    if real_path_off != path_off:
        path_off = real_path_off
        ei_off = (path_off + len(path) + 3) & ~3
        return build2(dev, start, length, path_off, ei_off)
    return build2(dev, start, length, path_off, ei_off)


def build2(dev, start, length, path_off, ei_off):
    path = dev.encode() + b'\x00'
    seq = []
    seq += load_addr(0, BASE + path_off)
    seq.append(mov_imm(1, 2))
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, NR_OPEN))
    seq.append(svc(0))
    seq.append(mov_reg(4, 0))
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, MEMERASE)
    seq += load_addr(2, BASE + ei_off)
    seq.append(mov_imm(7, NR_IOCTL))
    seq.append(svc(0))
    seq.append(mov_reg(5, 0))
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, NR_CLOSE))
    seq.append(svc(0))
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, NR_EXIT))
    seq.append(svc(0))

    blob = bytearray()
    blob += b''.join(struct.pack('<I', w) for w in seq)
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += path
    blob += b'\x00' * (ei_off - (path_off + len(path)))
    blob += struct.pack('<II', start, length)
    total = CODE_OFF + len(blob)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 5, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob)


if __name__ == '__main__':
    out = sys.argv[1]
    dev = sys.argv[2]
    start = int(sys.argv[3], 0)
    length = int(sys.argv[4], 0)
    data = build(dev, start, length)
    open(out, 'wb').write(data)
    print('wrote %s (%d bytes) device=%s start=0x%x len=0x%x' % (out, len(data), dev, start, length))
