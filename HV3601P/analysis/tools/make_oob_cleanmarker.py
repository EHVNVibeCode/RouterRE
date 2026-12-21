#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_oob_cleanmarker.py - sinh ELF ARM32 ghi JFFS2 OOB cleanmarker.

JFFS2 tren NAND dung cleanmarker 8 byte trong vung OOB trong (AUTO_OOB).
Neu ca phan vung khong co cleanmarker nao, JFFS2 tu choi mount:
  "Cowardly refusing to erase blocks on filesystem with no valid JFFS2 nodes"
  -> EIO.

ELF nay:
  1. open(dev, O_RDWR)
  2. lap qua tung erase block: ioctl(MEMWRITE, {start=i*erasesize, len=0,
     ooblen=8, usr_data=NULL, usr_oob=cm, mode=MTD_OPS_AUTO_OOB})
  3. close, exit(0) neu tat ca thanh cong; exit(-errno) neu loi.

Dung:
  python make_oob_cleanmarker.py out.elf <dev> [size_hex] [erasesize_hex]
Vi du:
  python make_oob_cleanmarker.py cm11.elf /dev/mtd11 0x200000 0x20000
  python make_oob_cleanmarker.py cm12.elf /dev/mtd12 0x3500000 0x20000
"""
import struct
import sys

BASE = 0x10000
CODE_OFF = 0x80
MEMWRITE = 0xC0304D18          # _IOWR('M', 24, struct mtd_write_req)
OOB_CM = bytes.fromhex('8519032008000000')   # magic 0x1985, type 0x2003, totlen 8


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


def cmp_imm(rd, imm):
    assert 0 <= imm <= 255, imm
    return 0xE3500000 | (rd << 16) | (imm & 0xFF)


def cmp_reg(rn, rm):
    return 0xE1500000 | (rn << 16) | rm


def movlt(rd, rm):
    return 0xB1A00000 | (rd << 12) | rm


def str_imm(rd, rn, imm=0):
    assert 0 <= imm <= 0xFFF
    return 0xE5800000 | (rn << 16) | (rd << 12) | imm


def add_reg(rd, rn, rm):
    return 0xE0800000 | (rn << 16) | (rd << 12) | rm


def gen(path_addr, req_addr, oob_addr, size, erasesize):
    seq = []
    seq += load_addr(0, path_addr)
    seq.append(mov_imm(1, 2))          # O_RDWR
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, 5))          # __NR_open
    seq.append(svc())
    seq.append(mov_reg(4, 0))          # r4 = fd
    seq.append(mov_imm(5, 0))          # r5 = first error
    seq.append(mov_imm(6, 0))          # r6 = start = 0
    seq += load_addr(8, size)          # r8 = end
    seq += load_addr(9, req_addr)      # r9 = req struct
    seq += load_addr(10, erasesize)    # r10 = step

    loop = len(seq)
    seq.append(str_imm(6, 9, 0))       # req.start = r6 (low 32 bit)
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, MEMWRITE)
    seq.append(mov_reg(2, 9))
    seq.append(mov_imm(7, 54))         # __NR_ioctl
    seq.append(svc())
    seq.append(cmp_imm(0, 0))
    seq.append(movlt(5, 0))            # if (ret < 0) r5 = ret
    seq.append(add_reg(6, 6, 10))      # r6 += erasesize
    seq.append(cmp_reg(6, 8))
    br = len(seq)
    seq.append(0)                      # BLO loop (patched below)
    off = (loop - (br + 2)) * 4
    seq[br] = 0x3A000000 | ((off >> 2) & 0xFFFFFF)

    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 6))          # __NR_close
    seq.append(svc())
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, 1))          # __NR_exit
    seq.append(svc())
    return seq


def build(dev, size, erasesize, start=0):
    if size <= 0 or size % erasesize:
        raise SystemExit('size phai la boi so cua erasesize')
    path = dev.encode() + b'\x00'
    n_instr = len(gen(0, 0, 0, size, erasesize))
    path_off = CODE_OFF + 4 * n_instr
    req_off = (path_off + len(path) + 7) & ~7
    oob_off = req_off + 48
    total = oob_off + len(OOB_CM)

    path_addr = BASE + path_off
    req_addr = BASE + req_off
    oob_addr = BASE + oob_off

    seq = gen(path_addr, req_addr, oob_addr, size, erasesize)
    code = b''.join(struct.pack('<I', w) for w in seq)
    if len(code) > path_off - CODE_OFF:
        raise SystemExit('code overflow')

    blob = bytearray()
    blob += code
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += path
    blob += b'\x00' * (req_off - (path_off + len(path)))

    blob += struct.pack('<QQQQQ', start, 0, len(OOB_CM), 0, oob_addr)
    blob += struct.pack('<B7x', 1)          # MTD_OPS_AUTO_OOB
    blob += OOB_CM
    total = CODE_OFF + len(blob)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    # p_flags=7 (R+W+X): vong lap ghi truc tiep vao req.start trong data segment
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    dev = sys.argv[2]
    size = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x200000
    erasesize = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0x20000
    start = int(sys.argv[5], 0) if len(sys.argv) > 5 else 0
    elf = build(dev, size, erasesize, start)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) dev=%s size=0x%X erasesize=0x%X blocks=%d'
          % (out, len(elf), dev, size, erasesize, size // erasesize))
