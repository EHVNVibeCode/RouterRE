r"""Recon truc tiep router H196A qua telnet. Chi doc, khong ghi."""
import os
import sys

sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

HOST = "192.168.33.1"
USER = "admin"
PW   = "<password>"
OUT  = r"Z:\VMShare\Router\H196A\recon_live"
os.makedirs(OUT, exist_ok=True)

CMDS = [
    "id",
    "uname -a",
    "cat /proc/cpuinfo",
    "cat /proc/mtd",
    "cat /proc/partitions",
    "cat /proc/cmdline",
    "df -h",
    "df -k",
    "df -Pk /tmp /var /mnt",
    "free",
    "cat /proc/meminfo",
    "mount",
    "ls -la /",
    "ls -la /etc/inittab /etc/fstab /etc/rc* /etc/init.d 2>&1",
    "cat /etc/inittab",
    "cat /etc/fstab",
    "ps w",
    "ls -la /mnt 2>&1",
    "ls -la /var/tmp 2>&1 | head -40",
    "ls -la /usercfg 2>&1 | head -40",
    "find / -maxdepth 4 -name 'boot.sh' -o -name '*.sh' 2>/dev/null | head -80",
]

t = login(HOST, USER, PW)
print("===BANNER===")
print(t.banner.decode("latin1", "replace"))
full = t.banner
for c in CMDS:
    r = run(t, c)
    full += b"\n===CMD " + c.encode() + b"===\n" + r
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
with open(os.path.join(OUT, "recon.txt"), "wb") as f:
    f.write(full)
print("\nSaved ->", os.path.join(OUT, "recon.txt"))
