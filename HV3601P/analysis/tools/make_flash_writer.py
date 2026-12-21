#!/usr/bin/env python3
"""
make_flash_writer.py - sinh ELF ARM32 tinh de ghi mot payload vao mot MTD
tai offset cho truoc, bang open+lseek+write (khong can libc).

Dung:
    python make_flash_writer.py <out_elf> <payload_file> <offset_hex> [device]
Mac dinh device = /dev/mtd8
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


def gen_seq(path_addr, pay_addr, pay_len, offset):
    seq = []
    seq += load_addr(0, path_addr)
    seq.append(mov_imm(1, 2))       # O_RDWR
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, 5))       # __NR_open
    seq.append(svc(0))
    seq.append(mov_reg(4, 0))       # r4 = fd
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, offset & 0xFFFFFFFF)
    seq.append(mov_imm(2, (offset >> 32) & 0xFF))
    seq.append(mov_imm(3, 0))       # SEEK_SET
    seq.append(mov_imm(7, 19))      # __NR_lseek
    seq.append(svc(0))
    seq.append(mov_reg(0, 4))
    seq += load_addr(1, pay_addr)
    seq += load_addr(2, pay_len)
    seq.append(mov_imm(7, 4))       # __NR_write
    seq.append(svc(0))
    seq.append(mov_reg(5, 0))       # r5 = write ret
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 6))       # __NR_close
    seq.append(svc(0))
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, 1))       # __NR_exit(write_ret)
    seq.append(svc(0))
    return seq


def build(payload, offset, dev):
    path = dev.encode() + b'\x00'
    n = len(gen_seq(0, 0, 0, 0))
    path_off = CODE_OFF + 4 * n
    pay_off = (path_off + len(path) + 3) & ~3
    seq = gen_seq(BASE + path_off, BASE + pay_off, len(payload), offset)

    blob = bytearray()
    blob += b''.join(struct.pack('<I', w) for w in seq)
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += path
    blob += b'\x00' * (pay_off - (path_off + len(path)))
    blob += payload
    total = CODE_OFF + len(blob)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 5, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob), n


if __name__ == '__main__':
    out = sys.argv[1]
    payload = open(sys.argv[2], 'rb').read()
    offset = int(sys.argv[3], 0)
    dev = sys.argv[4] if len(sys.argv) > 4 else '/dev/mtd8'
    elf, n = build(payload, offset, dev)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes), dev=%s payload=%d offset=0x%x instr=%d' % (
        out, len(elf), dev, len(payload), offset, n))
