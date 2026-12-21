r"""Xac nhan ban do flash bang cach so sanh mtd0 offset voi mtd8."""
import os, sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

HOST, USER, PW = "192.168.33.1", "admin", "<password>"
OUT = r"Z:\VMShare\Router\H196A\recon_live"

CMDS = [
    "hexdump -C -s 0x00d40000 -n 48 /dev/mtd0",
    "hexdump -C -n 48 /dev/mtd8",
    "hexdump -C -s 0x00700000 -n 48 /dev/mtd0",
    "hexdump -C -s 0x00a20000 -n 48 /dev/mtd0",
    "hexdump -C -s 0x00300000 -n 48 /dev/mtd0",
    "hexdump -C -s 0x00500000 -n 48 /dev/mtd0",
    "hexdump -C -s 0x01c80000 -n 16 /dev/mtd0",
    "hexdump -C -s 0x01c7fff0 -n 16 /dev/mtd0",
    "hexdump -C -s 0x07fffff0 -n 16 /dev/mtd0",
    "cat /proc/zte/verinfo/softVersion /proc/zte/verinfo/bootVersion /proc/zte/verinfo/versionstates /proc/zte/verinfo/verdate 2>&1",
]

t = login(HOST, USER, PW)
full = t.banner
for c in CMDS:
    r = run(t, c)
    full += b"\n===CMD " + c.encode() + b"===\n" + r
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
with open(os.path.join(OUT, "flashmap.txt"), "wb") as f:
    f.write(full)
