#!/usr/bin/env python3
"""
make_mtd_writer.py - sinh ELF ARM32 tinh ghi/erase MTD, khong can libc.

Ho tro:
  - open(O_RDWR) + lseek + write
  - MEMERASE ioctl truoc khi ghi (erase 1 vung)

Dung:
  python make_mtd_writer.py <out_elf> <payload_file|-> <offset_hex> [device] [--erase] [--erase-len HEX]

Vi du:
  python make_mtd_writer.py /tmp/w.bin block129_cipher.bin 0x1A80000 /dev/mtd0 --erase
"""
import sys, struct

BASE = 0x10000
CODE_OFF = 0x80
MEMERASE = 0x40084D02     # _IOW('M', 2, struct erase_info_user)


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


def gen(path_addr, pay_addr, pay_len, ei_addr, offset, do_erase, do_write):
    seq = []
    seq += load_addr(0, path_addr)
    seq.append(mov_imm(1, 2))          # O_RDWR
    seq.append(mov_imm(2, 0))
    seq.append(mov_imm(7, 5))          # __NR_open
    seq.append(svc())
    seq.append(mov_reg(4, 0))          # r4 = fd

    if do_erase:
        seq.append(mov_reg(0, 4))
        seq += load_addr(1, MEMERASE)
        seq += load_addr(2, ei_addr)
        seq.append(mov_imm(7, 54))     # __NR_ioctl
        seq.append(svc())
        if not do_write:
            seq.append(mov_reg(5, 0))  # r5 = erase ret

    if do_write:
        seq.append(mov_reg(0, 4))
        seq += load_addr(1, offset & 0xFFFFFFFF)
        seq.append(mov_imm(2, (offset >> 32) & 0xFF))
        seq.append(mov_imm(3, 0))      # SEEK_SET
        seq.append(mov_imm(7, 19))     # __NR_lseek
        seq.append(svc())
        seq.append(mov_reg(0, 4))
        seq += load_addr(1, pay_addr)
        seq += load_addr(2, pay_len)
        seq.append(mov_imm(7, 4))      # __NR_write
        seq.append(svc())
        seq.append(mov_reg(5, 0))      # r5 = write ret

    # fsync + close
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 118))        # __NR_fsync
    seq.append(svc())
    seq.append(mov_reg(0, 4))
    seq.append(mov_imm(7, 6))          # __NR_close
    seq.append(svc())
    seq.append(mov_reg(0, 5))
    seq.append(mov_imm(7, 1))          # __NR_exit
    seq.append(svc())
    return seq


def build(payload, offset, dev, do_erase=False, erase_len=0x20000, do_write=True):
    path = dev.encode() + b'\x00'
    n = len(gen(0, 0, 0, 0, 0, do_erase, do_write))
    path_off = CODE_OFF + 4 * n
    ei_off = (path_off + len(path) + 3) & ~3
    pay_off = (ei_off + (8 if do_erase else 0) + 3) & ~3
    seq = gen(BASE + path_off, BASE + pay_off, len(payload),
              BASE + ei_off, offset, do_erase, do_write)

    blob = bytearray()
    blob += b''.join(struct.pack('<I', w) for w in seq)
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += path
    blob += b'\x00' * (ei_off - (path_off + len(path)))
    if do_erase:
        blob += struct.pack('<II', offset & 0xFFFFFFFF, erase_len & 0xFFFFFFFF)
    blob += b'\x00' * (pay_off - (ei_off + (8 if do_erase else 0)))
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
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    out = args[0]
    payload = b'' if args[1] == '-' else open(args[1], 'rb').read()
    offset = int(args[2], 0)
    dev = args[3] if len(args) > 3 else '/dev/mtd0'
    do_erase = '--erase' in flags
    erase_len = 0x20000
    for f in flags:
        if f.startswith('--erase-len='):
            erase_len = int(f.split('=', 1)[1], 0)
    do_write = len(payload) > 0
    elf, n = build(payload, offset, dev, do_erase, erase_len, do_write)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) dev=%s off=0x%x payload=%d erase=%s len=0x%x instr=%d' % (
        out, len(elf), dev, offset, len(payload), do_erase, erase_len, n))
