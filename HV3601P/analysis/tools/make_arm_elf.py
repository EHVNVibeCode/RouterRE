#!/usr/bin/env python3
"""
make_arm_elf.py - sinh ELF ARM32 tĩnh tối giản (không libc) để gọi syscall mount(2).

Dùng để kiểm tra/remount các mount point khi BusyBox mount bỏ qua "remount".

    python make_arm_elf.py <out> <dir> <flags_hex> [dev]
      dir      : mount point, vd "/" hoac "/usercfg"
      flags_hex: flags cho mount(2), vd 0x20 = MS_REMOUNT, 0x21 = MS_REMOUNT|MS_RDONLY
      dev      : (tuy chon) ten thiet bi, vd /dev/mtdblock8
"""
import struct, sys

def arm_mov_imm(rd, imm8):
    return 0xE3A00000 | (rd << 12) | (imm8 & 0xFF)

def arm_movw(rd, imm16):
    # MOVW rd, #imm16  (ARMv7, cond=1110)
    return 0xE3000000 | ((imm16 & 0xF000) << 4) | (rd << 12) | (imm16 & 0x0FFF)

def arm_add_pc(rd, off):
    assert 0 <= off <= 255, off
    return 0xE28F0000 | (rd << 12) | off

def arm_svc(nr):
    return 0xEF000000 | nr

NR_MOUNT = 21
NR_EXIT = 1


def build(directory, flags, dev):
    code_off = 0x80
    # instructions use ADR with label placed right after code; we compute after layout
    words = [0] * 8
    strs = directory.encode() + b"\x00"
    dev_off = None
    if dev is not None:
        dev_off = len(strs)
        strs += dev.encode() + b"\x00"

    # layout: instructions then strings
    n_instr = 9
    str_base = code_off + 4 * n_instr
    dir_addr = str_base
    dev_addr = str_base + dev_off if dev is not None else 0

    # We will build a small literal-free sequence:
    #  r0 = dev (or 0)
    #  r1 = dir
    #  r2 = 0
    #  r3 = flags
    #  r4 = 0
    #  r7 = 21
    #  svc 0
    #  r7 = 1 ; svc 0   -> 9 instructions actually
    # Use: movw for flags>255
    seq = []
    # addr of each instruction = code_off + 4*index
    def pc_of(idx):
        return code_off + 4 * idx + 8

    # r0
    if dev is None:
        seq.append(arm_mov_imm(0, 0))
    else:
        # r0 = pc + (dev_addr - pc_of(0))
        seq.append(arm_add_pc(0, dev_addr - pc_of(0)))
    # r1 = dir
    seq.append(arm_add_pc(1, dir_addr - pc_of(1)))
    # r2 = 0
    seq.append(arm_mov_imm(2, 0))
    # r3 = flags
    if flags <= 0xFF:
        seq.append(arm_mov_imm(3, flags))
    else:
        seq.append(arm_movw(3, flags))
    # r4 = 0
    seq.append(arm_mov_imm(4, 0))
    # r7 = NR_MOUNT
    seq.append(arm_mov_imm(7, NR_MOUNT))
    seq.append(arm_svc(0))
    # r7 = NR_EXIT ; svc
    seq.append(arm_mov_imm(7, NR_EXIT))
    seq.append(arm_svc(0))

    body = b"".join(struct.pack("<I", w) for w in seq) + strs
    total = str_base + len(strs)
    base = 0x10000
    code_addr = base + code_off

    e_ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
    ehdr = struct.pack("<16sHHIIIIIHHHHHH", e_ident, 2, 40, 1, code_addr, 52, 0,
                       0x05000200, 52, 32, 1, 0, 0, 0)
    phdr = struct.pack("<IIIIIIII", 1, 0, base, base, total, total, 5, 0x1000)
    head = ehdr + phdr
    if len(head) < code_off:
        head += b"\x00" * (code_off - len(head))
    return head + body


def octal(data):
    return "".join("\\%03o" % b for b in data)


if __name__ == "__main__":
    out = sys.argv[1]
    directory = sys.argv[2] if len(sys.argv) > 2 else "/"
    flags = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x20
    dev = sys.argv[4] if len(sys.argv) > 4 else None
    data = build(directory, flags, dev)
    open(out, "wb").write(data)
    print("wrote %s (%d bytes) dir=%r flags=0x%x dev=%r" % (out, len(data), directory, flags, dev))
    print("ESC=" + octal(data))
