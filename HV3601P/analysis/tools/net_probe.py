import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tnclient import login

M = "__MK__"


def run(t, cmd, total=30):
    t.send(cmd + "\n")
    t.send("echo " + M + "\n")
    r = t.read_until([M], idle=0.8, total=total)
    s = r.decode("latin1", "replace")
    i = s.rfind(M)
    return s[:i].rstrip() if i >= 0 else s


t = login("192.168.22.253", "admin", "admin")
try:
    for c in [
        "cat /proc/net/arp",
        "cat /proc/net/route",
        "ifconfig -a",
        "netstat -tn 2>/dev/null | grep -v LISTEN",
        "echo test > /tmp/tst.txt; wget -q -O /tmp/pr.txt http://192.168.22.1:8888/probe.txt; echo RC=$?; cat /tmp/pr.txt 2>&1",
    ]:
        print("=== " + c)
        print(run(t, c))
finally:
    t.close()
