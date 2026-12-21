import sys
sys.path.insert(0, r"C:\Users\EHVN\AppData\Local\Temp\opencode")
from tnclient import login

def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

t = login('192.168.22.253', 'admin', 'admin')
for c in [
    "ls -la /tmp /var 2>/dev/null",
    "rm -f /tmp/pull_*.gz /var/pull_*.gz /var/p8.gz /tmp/m3.gz /tmp/list*.txt; sync",
    "ls -la /tmp /var 2>/dev/null",
    "df -k",
]:
    r = run_m(t, c)
    print('=== %s ===' % c)
    print(r.decode('latin1', 'replace'))
t.close()
