r"""Recon tiep: init scripts, raw flash, device access."""
import os
import sys

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

HOST = "192.168.33.1"
USER = "admin"
PW   = "<password>"
OUT  = r"Z:\VMShare\Router\H196A\recon_live"

CMDS = [
    "cat /etc/init.norm",
    "cat /etc/init.debug",
    "cat /etc/origin_rc_pax",
    "cat /proc/zte/verinfo/loadtype 2>&1",
    "ls -la /dev/mtd* /dev/mtdblock* 2>&1",
    "hexdump -C -n 64 /dev/mtd0",
    "hexdump -C -n 64 /dev/mtd8",
    "hexdump -C -n 64 /dev/mtd4",
    "hexdump -C -n 64 /dev/mtd1",
    "hexdump -C -s 0x1c80000 -n 64 /dev/mtd0",
    "hexdump -C -s 0x04000000 -n 64 /dev/mtd0",
    "hexdump -C -s 0x07f00000 -n 64 /dev/mtd0",
    "cat /proc/iomem 2>&1",
    "ls -la /proc/zte 2>&1",
    "ls -la /proc/zte/verinfo 2>&1",
    "cat /etc/version /etc/oneFirmwareVersion /etc/ver_num_des 2>&1",
    "ls -la /bin /sbin /usr/bin /usr/sbin 2>&1",
]

t = login(HOST, USER, PW)
full = t.banner
for c in CMDS:
    r = run(t, c)
    full += b"\n===CMD " + c.encode() + b"===\n" + r
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
with open(os.path.join(OUT, "recon3.txt"), "wb") as f:
    f.write(full)
print("\nSaved ->", os.path.join(OUT, "recon3.txt"))
