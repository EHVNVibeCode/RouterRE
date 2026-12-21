r"""Thong tin chi tiet MTD tu sysfs."""
import os, sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

CMDS = [
    "ls -la /sys/class/mtd/mtd8/ /sys/class/mtd/mtd4/ 2>&1",
    "for d in /sys/class/mtd/mtd1 /sys/class/mtd/mtd4 /sys/class/mtd/mtd5 /sys/class/mtd/mtd6 /sys/class/mtd/mtd7 /sys/class/mtd/mtd8; do echo -n \"$d: \"; for f in name size erasesize writesize offset; do echo -n \"$f=\"; cat $d/$f 2>/dev/null | tr -d '\\n'; echo -n ' '; done; echo; done",
    "hexdump -C -n 32 /dev/mtd8ro 2>&1",
    "hexdump -C -s 0x01960000 -n 64 /dev/mtd0 2>&1",
    "hexdump -C -s 0x01900000 -n 32 /dev/mtd0 2>&1",
    "hexdump -C -s 0x03900000 -n 32 /dev/mtd0 2>&1",
    "cat /proc/zte/verinfo/versionstates 2>&1 | grep -i sign",
    "ls -la /kmodule/ 2>&1",
]

t = login("192.168.33.1", "admin", "<password>")
for c in CMDS:
    r = run(t, c)
    print("\n===CMD %s===" % c)
    print(r.decode("latin1", "replace"))
t.close()
