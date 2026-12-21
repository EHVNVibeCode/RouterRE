#!/usr/bin/env python3
"""Sinh ELF ARM32 ghi file tu /tmp vao MTD (erase 128KB tuong ung).

Su dung:
  python make_mtd_write_elf.py wr.elf /dev/mtd0 /tmp/test.bin 0x04000000
"""
import struct
import sys
from make_dump_elf import BASE, CODE_OFF, movi, movw, movt, load, movr, svc, \
    cmpi, subr, addr, addi, str_, Asm, align4

ERASE_BLOCK = 0x20000
MEMERASE = 0x40084D02   # _IOW('M',2,struct erase_info_user{start,length})


def build(dev, src, offset):
    a = Asm()
    # open(src, O_RDONLY) -> r4
    a.e(load(0, 0)); src_idx = len(a.seq) - 2
    a.e(movi(1, 0), movi(2, 0), movi(7, 5), svc(), movr(4, 0))
    a.e(cmpi(4, 0))
    a.b(0x4, 'err_open_src')
    # open(dev, O_RDWR) -> r5
    a.e(load(0, 0)); dev_idx = len(a.seq) - 2
    a.e(movi(1, 2), movi(2, 0), movi(7, 5), svc(), movr(5, 0))
    a.e(cmpi(5, 0))
    a.b(0x4, 'err_open_dev')
    # r9 = current offset
    a.e(load(9, offset))
    # r11 = &erase_req ; erase_req.length = 0x20000
    a.e(load(11, 0)); req_idx = len(a.seq) - 2
    a.e(load(1, ERASE_BLOCK), str_(1, 11, 4))
    # r12 = buffer base
    a.e(load(12, 0)); buf_idx = len(a.seq) - 2

    a.label('loop')
    a.e(movr(1, 12), load(2, ERASE_BLOCK), movr(0, 4), movi(7, 3), svc(), movr(6, 0))
    a.e(cmpi(6, 0))
    a.b(0xD, 'done')

    # erase_req.start = r9
    a.e(str_(9, 11, 0))
    # ioctl(fd_dev, MEMERASE, &req)
    a.e(movr(0, 5), load(1, MEMERASE), movr(2, 11), movi(7, 54), svc(), movr(8, 0))
    a.e(cmpi(8, 0))
    a.b(0x4, 'err_ioctl')    # BMI -> error

    # lseek(fd_dev, r9, SEEK_SET) truoc khi ghi
    a.e(movr(0, 5), movr(1, 9), movi(2, 0), movi(7, 19), svc())
    # write_all(fd_dev, buf, n)
    a.e(movr(8, 6), movr(3, 12))
    a.label('wloop')
    a.e(movr(0, 5), movr(1, 3), movr(2, 8), movi(7, 4), svc(), movr(6, 0))
    a.e(cmpi(6, 0))
    a.b(0xD, 'err_write')
    a.e(subr(8, 8, 6), addr(3, 3, 6))
    a.e(cmpi(8, 0))
    a.b(0x1, 'wloop')

    a.e(addi(9, 9, ERASE_BLOCK))
    a.b(0xE, 'loop')

    a.label('done')
    a.e(movr(0, 4), movi(7, 6), svc())
    a.e(movr(0, 5), movi(7, 6), svc())
    a.e(movi(0, 0), movi(7, 1), svc())
    a.label('err_open_src')
    a.e(movi(0, 10), movi(7, 1), svc())
    a.label('err_open_dev')
    a.e(movi(0, 11), movi(7, 1), svc())
    a.label('err_ioctl')
    a.e(movi(0, 13), movi(7, 1), svc())
    a.label('err_write')
    a.e(movi(0, 14), movi(7, 1), svc())
    a.resolve()

    # layout
    code_end = CODE_OFF + 4 * len(a.seq)
    src_off = align4(code_end)
    dev_off = align4(src_off + len(src) + 1)
    req_off = align4(dev_off + len(dev) + 1)
    buf_off = align4(req_off + 8)
    total = buf_off + ERASE_BLOCK

    def patch(idx, val):
        rd = (a.seq[idx] >> 12) & 0xF
        a.seq[idx] = movw(rd, val & 0xFFFF)
        a.seq[idx + 1] = movt(rd, (val >> 16) & 0xFFFF)

    patch(src_idx, BASE + CODE_OFF + src_off)
    patch(dev_idx, BASE + CODE_OFF + dev_off)
    patch(req_idx, BASE + CODE_OFF + req_off)
    patch(buf_idx, BASE + CODE_OFF + buf_off)
    a.resolve()

    img = bytearray()
    img += b''.join(struct.pack('<I', w) for w in a.seq)
    img += b'\x00' * (src_off - len(img)); img += src.encode() + b'\x00'
    img += b'\x00' * (dev_off - len(img)); img += dev.encode() + b'\x00'
    img += b'\x00' * (req_off - len(img)); img += b'\x00' * 8
    img += b'\x00' * (buf_off - len(img)); img += b'\x00' * ERASE_BLOCK
    assert len(img) == total, (len(img), total)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(img)


if __name__ == '__main__':
    out, dev, src = sys.argv[1], sys.argv[2], sys.argv[3]
    offset = int(sys.argv[4], 0)
    open(out, 'wb').write(build(dev, src, offset))
    print('wrote %s dev=%s src=%s off=%#x' % (out, dev, src, offset))
