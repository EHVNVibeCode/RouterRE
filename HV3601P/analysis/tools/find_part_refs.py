#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tim moi tham chieu toi bang partition tinh va cac bien pt_info."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

VML = r'Z:\VMShare\Router\router_live\vmlinux.bin'
BASE = 0xc0008000
d = open(VML, 'rb').read()
N = len(d)


def cstr(addr):
    off = addr - BASE
    if not (0 <= off < N):
        return '?'
    end = d.find(b'\0', off)
    return d[off:end].decode('latin1', 'replace')


def movw_imm(w):
    if (w & 0x0ff00000) == 0x03000000:
        return ((w >> 16) & 0xf) << 12 | (w & 0xfff)
    return None


def movt_imm(w):
    if (w & 0x0ff00000) == 0x03400000:
        return ((w >> 16) & 0xf) << 12 | (w & 0xfff)
    return None


TARGETS = {
    0xc0462358: 'static_part_table',
    0xc04c25f4: 'fnptr_slot',
    0xc0696690: 'ptPartition_info',
    0xc0696694: 'pt_info',
    0xc0696698: 'pt_info+4',
    0xc069669c: 'isOpenFW',
    0xc06966a0: 'zte_token',
    0xc069613c: 'bootPara',
}


def scan_imm_pairs():
    print('=== movw/movt pairs to targets (within 12 instrs) ===')
    words = [struct.unpack_from('<I', d, o)[0] for o in range(0, N - 4, 4)]
    for i, w in enumerate(words):
        m = movw_imm(w)
        if m is None:
            continue
        reg_lo = (w >> 12) & 0xf
        hi_found = None
        for j in range(i + 1, min(i + 12, len(words))):
            mt = movt_imm(words[j])
            if mt is not None and ((words[j] >> 12) & 0xf) == reg_lo:
                hi_found = (j, mt)
                break
        if hi_found:
            addr = (hi_found[1] << 16) | m
            if addr in TARGETS:
                print('  ref %08x -> %08x %s (movt@%08x)' % (BASE + i * 4, addr, TARGETS[addr], BASE + hi_found[0] * 4))


def scan_literals():
    print('=== literal words equal to targets ===')
    for off in range(0, N - 4, 4):
        v = struct.unpack_from('<I', d, off)[0]
        if v in TARGETS:
            print('  lit %08x = %08x %s' % (BASE + off, v, TARGETS[v]))


def scan_string_refs():
    print('=== refs to partition-name strings ===')
    strs = {0xc05695f0: 'rootfs', 0xc0569628: 'kernel1', 0xc0569630: 'kernel2',
            0xc0569654: 'other', 0xc05695f4: 'Whole flash', 0xc0569638: 'cuInformbin'}
    words = [struct.unpack_from('<I', d, o)[0] for o in range(0, N - 4, 4)]
    for i, w in enumerate(words):
        m = movw_imm(w)
        if m is None:
            continue
        reg_lo = (w >> 12) & 0xf
        for j in range(i + 1, min(i + 12, len(words))):
            mt = movt_imm(words[j])
            if mt is not None and ((words[j] >> 12) & 0xf) == reg_lo:
                addr = (mt << 16) | m
                if addr in strs:
                    print('  ref %08x -> %08x %s' % (BASE + i * 4, addr, strs[addr]))
                break
    for off in range(0, N - 4, 4):
        v = struct.unpack_from('<I', d, off)[0]
        if v in strs:
            print('  lit %08x = %08x %s' % (BASE + off, v, strs[v]))


scan_imm_pairs()
scan_literals()
scan_string_refs()
print('=== around c04c25f4 ===')
for i in range(0xc04c25d4, 0xc04c2634, 16):
    b = d[i - BASE:i - BASE + 16]
    print('%08x  %s | %s' % (i, b.hex(' '), ''.join(chr(c) if 32 <= c < 127 else '.' for c in b)))
