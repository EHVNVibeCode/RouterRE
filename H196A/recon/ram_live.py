r"""Doc chi tiet RAM tu router dang chay."""
import sys
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login, run

CMDS = [
    "cat /proc/iomem",
    "cat /proc/meminfo",
    "free",
    "cat /proc/cmdline",
    "grep -i mem /proc/zte/verinfo/* 2>&1",
]

t=login("192.168.33.1","admin","<password>")
for c in CMDS:
    r=run(t,c)
    print("\n=== %s ==="%c)
    print(r.decode("latin1","replace"))
t.close()
