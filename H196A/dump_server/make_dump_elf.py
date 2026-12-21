#!/usr/bin/env python3
"""Tao ELF ARM32 tinh de doc /dev/mtd0 va stream qua TCP ve PC.

Khong can cross-compiler: cac lenh ARM duoc ma hoa truc tiep.

Su dung:
  python make_dump_elf.py dump_main.elf  192.168.33.2 9000 main
  python make_dump_elf.py dump_oob.elf   192.168.33.2 9000 oob

che do 'main' : stream 0x08000000 byte main area (anh 128MB)
che do 'oob'  : stream 65536 trang * (2048 main + 64 OOB) = 132MB,
                dung ioctl MEMREADOOB (0xC0104D04).
"""
import struct
import sys

BASE = 0x10000
CODE_OFF = 0x80
DEV = b"/dev/mtd0\x00"


def movi(rd, imm):
    assert 0 <= imm <= 255
    return 0xE3A00000 | (rd << 12) | imm


def movw(rd, imm16):
    return 0xE3000000 | ((imm16 & 0xF000) << 4) | (rd << 12) | (imm16 & 0x0FFF)


def movt(rd, imm16):
    return 0xE3400000 | ((imm16 & 0xF000) << 4) | (rd << 12) | (imm16 & 0x0FFF)


def load(rd, val):
    return [movw(rd, val & 0xFFFF), movt(rd, (val >> 16) & 0xFFFF)]


def movr(rd, rm):
    return 0xE1A00000 | (rd << 12) | rm


def svc(n=0):
    return 0xEF000000 | n


def cmpi(rd, imm):
    assert 0 <= imm <= 255
    return 0xE3500000 | (rd << 16) | imm


def cmpr(rn, rm):
    return 0xE1500000 | (rn << 16) | rm


def subr(rd, rn, rm):
    return 0xE0400000 | (rn << 16) | (rd << 12) | rm


def addr(rd, rn, rm):
    return 0xE0800000 | (rn << 16) | (rd << 12) | rm


def encode_imm12(imm):
    """Ma hoa ARM modified immediate (imm8 ROR 2*rot)."""
    imm &= 0xFFFFFFFF
    for rot in range(16):
        n = 2 * rot
        v = ((imm << n) | (imm >> (32 - n))) & 0xFFFFFFFF if n else imm
        if v <= 0xFF:
            return (rot << 8) | v
    raise ValueError(hex(imm))


def addi(rd, rn, imm):
    return 0xE2800000 | (rn << 16) | (rd << 12) | encode_imm12(imm)


def str_(rd, base, off):
    return 0xE5800000 | (base << 16) | (rd << 12) | off


def branch(cond, target, cur):
    disp = (target - (cur + 8)) >> 2
    assert -(1 << 23) <= disp < (1 << 23)
    return (cond << 28) | 0x0A000000 | (disp & 0xFFFFFF)


def align4(x):
    return (x + 3) & ~3


class Asm:
    def __init__(self):
        self.seq = []
        self.labels = {}
        self.pending = []

    def e(self, *words):
        for w in words:
            if isinstance(w, (list, tuple)):
                self.seq.extend(w)
            else:
                self.seq.append(w)

    def label(self, name):
        self.labels[name] = len(self.seq)

    def b(self, cond, name):
        self.pending.append((len(self.seq), cond, name))
        self.seq.append(0)

    def resolve(self):
        cs = BASE + CODE_OFF
        for idx, cond, name in self.pending:
            self.seq[idx] = branch(cond, cs + 4 * self.labels[name], cs + 4 * idx)


def build(host, port, mode, dev_path='/dev/mtd0', start=0, length=0):
    dev_name = dev_path.encode() + b'\x00'
    a = Asm()

    # ---------- open(device, O_RDONLY) -> r4 ----------
    a.e(load(0, BASE + 0))            # placeholder, patched after layout
    a.e(movi(1, 0), movi(2, 0), movi(7, 5), svc(), movr(4, 0))
    if start:
        # lseek(fd, start, SEEK_SET)
        a.e(movr(0, 4), load(1, start), movi(2, 0), movi(3, 0),
            movi(7, 19), svc())
    # NOTE: this must be the index of the very first instruction (the
    # placeholder load(0, ...)).  Computing it as len(seq)-7 is wrong when
    # `start` is non-zero because the lseek block is also 7 words long and
    # would get patched instead, breaking both open() and lseek().
    open_path_idx = 0

    # ---------- socket(AF_INET, SOCK_STREAM, 0) -> r5 ----------
    a.e(movi(0, 2), movi(1, 1), movi(2, 0), load(7, 281), svc(), movr(5, 0))

    # ---------- connect(r5, sockaddr, 16) ----------
    a.e(load(1, BASE + 0))            # r1 = sockaddr (placeholder)
    sockaddr_idx = len(a.seq) - 2
    a.e(movi(2, 16), movr(0, 5), load(7, 283), svc())

    # r10 = 0 (upper half of OOB start, always zero)
    a.e(movi(10, 0))

    if mode == 'main':
        a.e(load(11, BASE + 0))       # r11 = buffer base (placeholder)
        buf_ptr_idx = len(a.seq) - 2
        a.e(load(2, min(0x10000, length) if length else 0x10000))
        if length:
            a.e(load(9, length))      # r9 = tong so byte can doc
        a.label('read_loop')
        if length:
            a.e(cmpi(9, 0))
            a.b(0xD, 'done')
        a.e(movr(1, 11), movr(12, 11))  # reset read/write pointers each loop
        a.e(movr(0, 4), movi(7, 3), svc(), movr(6, 0))
        a.e(cmpi(6, 0))
        a.b(0xD, 'done')              # BLE done
        if length:
            a.e(subr(9, 9, 6))
        a.e(movr(8, 6))               # remaining = n
        a.label('write_loop')
        a.e(movr(0, 5), movr(1, 12), movr(2, 8), movi(7, 4), svc(), movr(6, 0))
        a.e(cmpi(6, 0))
        a.b(0xD, 'sockerr')
        a.e(subr(8, 8, 6), addr(12, 12, 6))
        a.e(cmpi(8, 0))
        a.b(0xD, 'write_loop')        # BNE? use BNE below
        # replace: need BNE write_loop -> we used BLE; fix by re-emitting compare
        a.seq.pop()                   # remove wrong branch
        a.pending.pop()
        a.b(0x1, 'write_loop')        # BNE write_loop
        a.b(0xE, 'read_loop')
    else:
        a.e(load(11, BASE + 0))       # placeholder: oob_req address
        oobreq_idx = len(a.seq) - 2
        a.e(load(3, BASE + 0))        # r3 = page buffer base (placeholder)
        page_ptr_idx = len(a.seq) - 2
        a.e(movi(9, 0))               # r9 = physical page offset
        a.label('page_loop')
        a.e(movr(12, 3))              # reset page pointer each loop
        # read one page -> r12
        a.e(movr(0, 4), movr(1, 12), load(2, 2048), movi(7, 3), svc(), movr(6, 0))
        a.e(cmpi(6, 0))
        a.b(0xD, 'done')
        # oob_req.start = r9 (u32); length/ptr da duoc khoi tao
        a.e(str_(9, 11, 0))
        # write main 2048 bytes (write_all)
        a.e(movr(8, 6))
        a.label('main_write_loop')
        a.e(movr(0, 5), movr(1, 12), movr(2, 8), movi(7, 4), svc(), movr(6, 0))
        a.e(cmpi(6, 0))
        a.b(0xD, 'sockerr')
        a.e(subr(8, 8, 6), addr(12, 12, 6))
        a.e(cmpi(8, 0))
        a.b(0x1, 'main_write_loop')
        # ioctl(fd_in, MEMREADOOB, &req)
        a.e(movr(0, 4), load(1, 0xC00C4D04), movr(2, 11), movi(7, 54), svc(), movr(8, 0))
        a.e(cmpi(8, 0))
        a.b(0x4, 'oob_failed')        # BMI oob_failed (negative)
        a.e(load(1, BASE + 0))        # placeholder: oob_buf address
        oobbuf_idx = len(a.seq) - 2
        a.e(movi(2, 64))
        a.b(0xE, 'oob_write')
        a.label('oob_failed')
        a.e(load(1, BASE + 0))        # placeholder: zero buffer address
        zerobuf_idx = len(a.seq) - 2
        a.e(movi(2, 64))
        a.label('oob_write')
        a.e(movr(0, 5), movi(7, 4), svc())
        a.e(addi(9, 9, 2048))
        a.b(0xE, 'page_loop')

    a.label('done')
    a.e(movr(0, 4), movi(7, 6), svc())
    a.e(movr(0, 5), movi(7, 6), svc())
    a.e(movi(0, 0), movi(7, 1), svc())
    a.label('sockerr')
    a.e(movi(0, 2), movi(7, 1), svc())

    a.resolve()

    # ---------- layout ----------
    code_end = CODE_OFF + 4 * len(a.seq)
    dev_off = align4(code_end)
    sockaddr_off = align4(dev_off + len(dev_name))

    # sockaddr_in: family=2, port, ipv4, zero[8]
    ip = [int(x) for x in host.split('.')]
    sa = struct.pack('<H', 2) + struct.pack('>H', port) + bytes(ip) + b'\x00' * 8

    if mode == 'main':
        oobreq_off = sockaddr_off + len(sa)
        oobbuf_off = oobreq_off
        zerobuf_off = oobbuf_off
        buf_off = align4(oobbuf_off)
        buf_size = 0x10000
        total = buf_off + buf_size
    else:
        oobreq_off = align4(sockaddr_off + len(sa))
        oobbuf_off = oobreq_off + 12
        zerobuf_off = oobbuf_off + 64
        buf_off = align4(zerobuf_off + 64)
        buf_size = 2048
        total = buf_off + buf_size

    # patch placeholder addresses
    def patch_placeholder(idx, addr_val):
        rd = (a.seq[idx] >> 12) & 0xF
        a.seq[idx] = movw(rd, addr_val & 0xFFFF)
        a.seq[idx + 1] = movt(rd, (addr_val >> 16) & 0xFFFF)

    patch_placeholder(open_path_idx, BASE + CODE_OFF + dev_off)
    patch_placeholder(sockaddr_idx, BASE + CODE_OFF + sockaddr_off)
    if mode == 'main':
        patch_placeholder(buf_ptr_idx, BASE + CODE_OFF + buf_off)
    else:
        patch_placeholder(oobreq_idx, BASE + CODE_OFF + oobreq_off)
        patch_placeholder(page_ptr_idx, BASE + CODE_OFF + buf_off)
        patch_placeholder(oobbuf_idx, BASE + CODE_OFF + oobbuf_off)
        patch_placeholder(zerobuf_idx, BASE + CODE_OFF + zerobuf_off)
        # oob_req.length = 64 at offset 8 (u32); ptr at offset 12
        req = bytearray(12)
        req[4:8] = struct.pack('<I', 64)
        req[8:12] = struct.pack('<I', BASE + CODE_OFF + oobbuf_off)
    a.resolve()  # patching did not change length

    # ---------- assemble image ----------
    img = bytearray()
    img += b''.join(struct.pack('<I', w) for w in a.seq)
    img += b'\x00' * (dev_off - len(img))
    img += dev_name
    img += b'\x00' * (sockaddr_off - len(img))
    img += sa
    if mode == 'oob':
        img += b'\x00' * (oobreq_off - len(img))
        img += req
        img += b'\x00' * (oobbuf_off - len(img))
        img += b'\x00' * 64          # oob_buf
        img += b'\x00' * 64          # zero buffer
    img += b'\x00' * (buf_off - len(img))
    img += b'\x00' * buf_size
    assert len(img) == total, (len(img), total)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(img)


if __name__ == '__main__':
    out = sys.argv[1]
    host = sys.argv[2]
    port = int(sys.argv[3])
    mode = sys.argv[4] if len(sys.argv) > 4 else 'main'
    blob = build(host, port, mode)
    open(out, 'wb').write(blob)
    print('wrote %s: %d bytes, mode=%s, host=%s:%d' % (out, len(blob), mode, host, port))
