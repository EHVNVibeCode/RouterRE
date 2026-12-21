#!/usr/bin/env python3
"""make_mtd_reader.py - sinh ELF ARM32 doc mot vung MTD ra file, khong libc.

Dung:
  python make_mtd_reader.py <out_elf> <out_file_on_router> <offset_hex> <len_hex> [device]

Vi du:
  python make_mtd_reader.py /tmp/rd.elf /tmp/rb.bin 0x1AA0000 0x20000 /dev/mtd0
"""
import sys, struct

BASE = 0x10000
CODE_OFF = 0x80
CHUNK = 0x800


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


def branch(cond, target, addr):
    """cond: 0xE=B, 0xD=BLE, etc."""
    disp = (target - (addr + 8)) >> 2
    assert -(1 << 23) <= disp < (1 << 23), disp
    return (cond << 28) | 0x0A000000 | (disp & 0xFFFFFF)


def build(out_file, offset, length, dev):
    assert length % CHUNK == 0, length
    c = dev.encode() + b'\x00'
    o = out_file.encode() + b'\x00'

    n_instr = 0
    # open dev
    n_instr += 2 + 3 + 1 + 1          # ldr addr(2), movs(3), mov r7, svc
    # lseek
    n_instr += 1 + 2 + 2 + 1 + 1      # mov r0, ldr addr(2)? see below
    # open out
    n_instr += 2 + 2 + 2 + 1 + 1
    # loop body + branches
    n_instr += 1 + 2 + 2 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1  # approx
    # done
    n_instr += 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1
    n_instr += 16                      # slack

    path_off = CODE_OFF + 4 * n_instr
    path_off = (path_off + 3) & ~3
    out_off = (path_off + len(c) + 3) & ~3
    buf_off = (out_off + len(o) + 3) & ~3
    total = CODE_OFF + (buf_off - CODE_OFF) + CHUNK

    code_start = BASE + CODE_OFF
    seq = []          # words
    labels = {}       # name -> index
    pending = []      # (index, cond, label)

    def emit(word):
        seq.append(word)

    def emit_ldr(rd, addr):
        seq.extend(load_addr(rd, addr))

    def label(name):
        labels[name] = len(seq)

    def br(cond, name):
        pending.append((len(seq), cond, name))
        seq.append(0)

    # open(dev, O_RDONLY)
    emit_ldr(0, BASE + path_off)
    emit(mov_imm(1, 0))
    emit(mov_imm(2, 0))
    emit(mov_imm(7, 5))
    emit(svc())
    emit(mov_reg(4, 0))               # r4 = fd_in

    # lseek(fd_in, offset, SEEK_SET)
    emit(mov_reg(0, 4))
    emit_ldr(1, offset & 0xFFFFFFFF)
    emit(mov_imm(2, 0))
    emit(mov_imm(3, 0))
    emit(mov_imm(7, 19))
    emit(svc())

    # open(out, O_WRONLY|O_CREAT|O_TRUNC, 0644)
    emit_ldr(0, BASE + out_off)
    emit_ldr(1, 0x241)
    emit_ldr(2, 0x1A4)
    emit(mov_imm(7, 5))
    emit(svc())
    emit(mov_reg(5, 0))               # r5 = fd_out

    emit_ldr(8, length)               # r8 = remaining
    label('loop')
    # if remaining <= 0 -> done
    emit(0xE3500000 | (8 << 16) | 0)  # cmp r8, #0
    br(0xD, 'done')                   # BLE done
    # read(fd_in, buf, CHUNK)
    emit(mov_reg(0, 4))
    emit_ldr(1, BASE + buf_off)
    emit_ldr(2, CHUNK)
    emit(mov_imm(7, 3))
    emit(svc())
    emit(mov_reg(6, 0))               # r6 = n
    emit(0xE3500000 | (6 << 16) | 0)  # cmp r6, #0
    br(0xD, 'done')                   # BLE done
    emit(0xE0488006)                  # sub r8, r8, r6

    # write(fd_out, buf, n)
    emit(mov_reg(0, 5))
    emit_ldr(1, BASE + buf_off)
    emit(mov_reg(2, 6))
    emit(mov_imm(7, 4))
    emit(svc())
    br(0xE, 'loop')

    label('done')
    # close(fd_in)
    emit(mov_reg(0, 4))
    emit(mov_imm(7, 6))
    emit(svc())
    # fsync(fd_out)
    emit(mov_reg(0, 5))
    emit(mov_imm(7, 118))
    emit(svc())
    # close(fd_out)
    emit(mov_reg(0, 5))
    emit(mov_imm(7, 6))
    emit(svc())
    # exit(0)
    emit(mov_imm(0, 0))
    emit(mov_imm(7, 1))
    emit(svc())

    # resolve branches
    for idx, cond, name in pending:
        seq[idx] = branch(cond, code_start + 4 * labels[name], code_start + 4 * idx)

    blob = bytearray()
    blob += b''.join(struct.pack('<I', w) for w in seq)
    blob += b'\x00' * (path_off - (CODE_OFF + len(blob)))
    blob += c
    blob += b'\x00' * (out_off - (path_off + len(c)))
    blob += o
    blob += b'\x00' * (buf_off - (out_off + len(o)))
    assert CODE_OFF + len(blob) == buf_off

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, code_start,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(blob) + b'\x00' * CHUNK


if __name__ == '__main__':
    out = sys.argv[1]
    out_file = sys.argv[2]
    offset = int(sys.argv[3], 0)
    length = int(sys.argv[4], 0)
    dev = sys.argv[5] if len(sys.argv) > 5 else '/dev/mtd0'
    elf = build(out_file, offset, length, dev)
    open(out, 'wb').write(elf)
    print('wrote %s (%d bytes) dev=%s off=0x%x len=0x%x -> %s' % (
        out, len(elf), dev, offset, length, out_file))
