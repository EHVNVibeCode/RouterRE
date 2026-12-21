r"""Recon tiep: co che boot, thu muc rw, tim script co the tiep can."""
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
    "cat /etc/rc",
    "ls -la /usercfg",
    "ls -la /defcfg",
    "ls -la /etc",
    "find / -name '*.sh' 2>/dev/null",
    "cat /etc/services",
    "cat /etc/passwd",
    "ls -la /var",
    "ls -la /var/tmp",
    "ls -la /root",
    "ls -la /home",
    "find /usercfg /defcfg -type f 2>/dev/null",
    "cat /proc/self/mounts",
    "dmesg | grep -i mtd",
    "dmesg | grep -i 'flash\\|partition'",
    "which tftp wget tar gzip gunzip dd cat chmod mount umount insmod",
    "busybox --list",
]

t = login(HOST, USER, PW)
full = t.banner
for c in CMDS:
    r = run(t, c)
    full += b"\n===CMD " + c.encode() + b"===\n" + r
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
with open(os.path.join(OUT, "recon2.txt"), "wb") as f:
    f.write(full)
print("\nSaved ->", os.path.join(OUT, "recon2.txt"))
