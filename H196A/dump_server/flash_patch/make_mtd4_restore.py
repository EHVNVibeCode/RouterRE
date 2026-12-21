#!/usr/bin/env python3
"""Sinh ELF ARM patch mtd4 (usercfg) thanh 64MB tai offset 0x04800000.

Dia chi da xac dinh tu /dev/mem:
  mtd4 mtd_info VA = 0xC6905000 (phys 0x46905000)
  size  @ +0x08 : 0x00200000 -> 0x04000000
  offset@ +0x258: 0x00300000 -> 0x04800000
"""
import struct
import sys
sys.path.insert(0, r'Z:\VMShare\Router\H196A\dump_server')
from make_dump_elf import BASE, CODE_OFF, movi, movw, movt, load, movr, svc, \
    cmpi, cmpr, Asm, align4

DEV_MEM = b"/dev/mem\x00"
PHYS_BASE = 0x46905000
SIZE_OFF = 0x08
OFF_OFF = 0x258
OLD_SIZE = 0x04000000
NEW_SIZE = 0x00200000
OLD_OFFSET = 0x04800000
NEW_OFFSET = 0x00300000


def build():
    a = Asm()
    # open("/dev/mem", O_RDWR) -> r4
    a.e(load(0, 0)); path_idx = len(a.seq) - 2
    a.e(movi(1, 2), movi(2, 0), movi(7, 5), svc(), movr(4, 0))
    a.e(cmpi(4, 0))
    a.b(0x4, 'E1')

    # stack buffer 4 bytes
    a.e(0xE24DD004)  # sub sp, sp, #4

    def check_write(addr, expected, newval, errcode):
        # read u32
        a.e(movr(0, 4), load(1, addr), movi(2, 0), movi(7, 19), svc())
        a.e(movr(0, 4), movr(1, 13), movi(2, 4), movi(7, 3), svc())
        a.e(cmpi(0, 4))
        a.b(0x1, 'E%d' % (errcode + 10))
        a.e(load(2, expected))
        a.e(0xE59D3000)  # ldr r3, [r13]  (gia tri doc duoc)
        a.e(cmpr(3, 2))
        a.b(0x1, 'E%d' % errcode)
        # write new u32
        a.e(movr(0, 4), load(1, addr), movi(2, 0), movi(7, 19), svc())
        a.e(load(2, newval))
        a.e(0xE58D2000)  # str r2,[r13]
        a.e(movr(0, 4), movr(1, 13), movi(2, 4), movi(7, 4), svc())
        a.e(cmpi(0, 4))
        a.b(0x1, 'E%d' % (errcode + 10))

    check_write(PHYS_BASE + SIZE_OFF, OLD_SIZE, NEW_SIZE, 2)
    check_write(PHYS_BASE + OFF_OFF, OLD_OFFSET, NEW_OFFSET, 4)

    a.e(movi(5, 0))
    a.b(0xE, 'done')
    for code in (1, 2, 3, 4, 12, 14):
        a.label('E%d' % code)
        a.e(movi(5, code & 0xFF))
    a.label('done')
    a.e(movr(0, 4), movi(7, 6), svc())
    a.e(movr(0, 5), movi(7, 1), svc())
    a.resolve()

    code_end = CODE_OFF + 4 * len(a.seq)
    path_off = align4(code_end)
    total = path_off + len(DEV_MEM)

    rd = (a.seq[path_idx] >> 12) & 0xF
    a.seq[path_idx] = movw(rd, (BASE + CODE_OFF + path_off) & 0xFFFF)
    a.seq[path_idx + 1] = movt(rd, ((BASE + CODE_OFF + path_off) >> 16) & 0xFFFF)
    a.resolve()

    img = bytearray()
    img += b''.join(struct.pack('<I', w) for w in a.seq)
    img += b'\x00' * (path_off - len(img))
    img += DEV_MEM
    assert len(img) == total, (len(img), total)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(img)


if __name__ == '__main__':
    open('mtd4_restore.elf', 'wb').write(build())
    print('wrote mtd4_restore.elf')
