r"""Tim bang phan vung trong U-Boot: con tro dang offset + tham chieu LDR literal."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

P = r"Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin"
UB = open(P, "rb").read(0x100000)
BASE = 0x47F00000

NAMES = {
    0x5687D: "str:read other failed", 0x56909: "str:erase other failed",
    0x5691E: "str:write other failed", 0x56A68: "str:other-1",
    0x56AAC: "str:kernel1", 0x56AB4: "str:rootfs",
    0x56ABB: "str:rootfs1", 0x56AC3: "str:other-2",
    0x579BA: "str:wifi", 0x57CAE: "str:mtdparts-1", 0x57D9A: "str:mtdparts-2",
}

print("=== 1. 32-bit words = raw string offsets ===")
for val, name in NAMES.items():
    pat = struct.pack("<I", val)
    hits = []
    i = UB.find(pat)
    while i != -1:
        if i % 4 == 0:
            hits.append(i)
        i = UB.find(pat, i + 1)
    if hits:
        print("  %#06x %-24s -> %s" % (val, name, " ".join(hex(h) for h in hits[:20])))

print("\n=== 2. 32-bit words = relocated VA ===")
for val, name in NAMES.items():
    pat = struct.pack("<I", BASE + val)
    hits = []
    i = UB.find(pat)
    while i != -1:
        if i % 4 == 0:
            hits.append(i)
        i = UB.find(pat, i + 1)
    if hits:
        print("  %#08x %-24s -> %s" % (BASE + val, name, " ".join(hex(h) for h in hits[:20])))

print("\n=== 3. LDR literal references into 0x5cd00..0x5ce00 ===")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False
found = 0
for ins in md.disasm(UB, BASE):
    if ins.mnemonic in ("ldr", "ldr.w"):
        # literal form: ldr rX, [pc, #imm]
        if "[pc" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[1].rstrip("]"))
            except Exception:
                continue
            target = ins.address + 8 + imm
            off = target - BASE
            if 0x5CD00 <= off <= 0x5CE00:
                print("  insn @%#08x (file %#06x): %-24s -> target %#08x (file %#06x)"
                      % (ins.address, ins.address - BASE, ins.mnemonic + " " + ins.op_str, target, off))
                found += 1
print("  total", found)
