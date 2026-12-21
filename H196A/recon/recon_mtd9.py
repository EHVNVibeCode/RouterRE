r"""Kiem tra /dev/mtd9 va sysfs MTD."""
import os
import sys

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

HOST, USER, PW = "192.168.33.1", "admin", "<password>"
OUT = r"Z:\VMShare\Router\H196A\recon_live"

CMDS = [
    "ls -la /sys/class/mtd/ 2>&1",
    "for d in /sys/class/mtd/mtd*; do echo -n \"$d \"; cat $d/name $d/size $d/erasesize 2>&1 | tr '\\n' ' '; echo; done",
    "cat /sys/class/mtd/mtd9/dev /sys/class/mtd/mtd9/name /sys/class/mtd/mtd9/size 2>&1",
    "hexdump -C -n 64 /dev/mtd9 2>&1",
    "hexdump -C -s 0x01000000 -n 32 /dev/mtd9 2>&1",
    "hexdump -C -n 32 /dev/mtdblock9 2>&1",
    "cat /proc/mtd",
    "hexdump -C -s 0x01800000 -n 32 /dev/mtd0 2>&1",
    "hexdump -C -s 0x02000000 -n 32 /dev/mtd0 2>&1",
]

t = login(HOST, USER, PW)
full = t.banner
for c in CMDS:
    r = run(t, c)
    full += b"\n===CMD " + c.encode() + b"===\n" + r
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
with open(os.path.join(OUT, "mtd9.txt"), "wb") as f:
    f.write(full)
print("\nSaved ->", os.path.join(OUT, "mtd9.txt"))
