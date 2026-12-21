#!/usr/bin/env python3
"""ELF ARM chuan doan: exit code = ket qua cua mot syscall.

  python make_diag_elf.py diag.elf open|socket|connect|read <host> <port>
"""
import struct
import sys
sys.path.insert(0, r'Z:\VMShare\Router\H196A\dump_server')
from make_dump_elf import (BASE, CODE_OFF, DEV, movi, movw, movt, load, movr,
                           svc, Asm, align4)


def build(stage, host, port):
    a = Asm()
    a.e(load(0, 0))
    open_idx = len(a.seq) - 2
    a.e(movi(1, 0), movi(2, 0), movi(7, 5), svc(), movr(4, 0))
    if stage == 'open':
        a.e(movr(0, 4), movi(7, 1), svc())
        return finish(a, open_idx, None, stage, host, port, extra=None)

    a.e(movi(0, 2), movi(1, 1), movi(2, 0), load(7, 281), svc(), movr(5, 0))
    if stage == 'socket':
        a.e(movr(0, 5), movi(7, 1), svc())
        extra = None
    else:
        a.e(load(0, 0))
        sa_idx = len(a.seq) - 2
        a.e(movi(1, 16), load(7, 283), svc(), movr(6, 0))
        if stage == 'connect':
            a.e(movr(0, 6), movi(7, 1), svc())
            extra = None
        else:  # read
            a.e(movr(0, 4), load(1, 0), movi(2, 16), movi(7, 3), svc(), movr(6, 0))
            a.e(movr(0, 6), movi(7, 1), svc())
            extra = ('readbuf',)
    return finish(a, open_idx, sa_idx if stage in ('connect', 'read') else None,
                  stage, host, port, extra)


def finish(a, open_idx, sa_idx, stage, host, port, extra):
    a.resolve()
    code_end = CODE_OFF + 4 * len(a.seq)
    dev_off = align4(code_end)
    ip = [int(x) for x in host.split('.')]
    sa = struct.pack('<H', 2) + struct.pack('>H', port) + bytes(ip) + b'\x00' * 8
    sa_off = align4(dev_off + len(DEV)) if sa_idx is not None else dev_off + len(DEV)
    readbuf_off = align4(sa_off + len(sa)) if extra else sa_off + len(sa)
    total = readbuf_off + (64 if extra else 0)

    def patch(idx, val):
        rd = (a.seq[idx] >> 12) & 0xF
        a.seq[idx] = movw(rd, val & 0xFFFF)
        a.seq[idx + 1] = movt(rd, (val >> 16) & 0xFFFF)

    patch(open_idx, BASE + CODE_OFF + dev_off)
    if sa_idx is not None:
        patch(sa_idx, BASE + CODE_OFF + sa_off)
    if extra:
        # patch load(1, 0) of read buffer: it is 8 words before exit? find by pattern
        for i, w in enumerate(a.seq):
            if (w & 0xFFF0F000) == 0xE3000000 and ((w >> 12) & 0xF) == 1 and i + 1 < len(a.seq) and a.seq[i + 1] == movt(1, 0):
                a.seq[i] = movw(1, (BASE + CODE_OFF + readbuf_off) & 0xFFFF)
                a.seq[i + 1] = movt(1, ((BASE + CODE_OFF + readbuf_off) >> 16) & 0xFFFF)
                break
    a.resolve()

    img = bytearray()
    img += b''.join(struct.pack('<I', w) for w in a.seq)
    img += b'\x00' * (dev_off - len(img))
    img += DEV
    img += b'\x00' * (sa_off - len(img))
    if sa_idx is not None:
        img += sa
    img += b'\x00' * (readbuf_off - len(img))
    if extra:
        img += b'\x00' * 64
    assert len(img) == total, (len(img), total)

    e_ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + b'\x00' * 8
    ehdr = struct.pack('<16sHHIIIIIHHHHHH', e_ident, 2, 40, 1, BASE + CODE_OFF,
                       52, 0, 0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack('<IIIIIIII', 1, 0, BASE, BASE, total, total, 7, 0x1000)
    head = ehdr + phdr
    head += b'\x00' * (CODE_OFF - len(head))
    return head + bytes(img)


if __name__ == '__main__':
    out, stage = sys.argv[1], sys.argv[2]
    host = sys.argv[3] if len(sys.argv) > 3 else '192.168.33.2'
    port = int(sys.argv[4]) if len(sys.argv) > 4 else 9000
    blob = build(stage, host, port)
    open(out, 'wb').write(blob)
    print('wrote %s stage=%s len=%d' % (out, stage, len(blob)))
