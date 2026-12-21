import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\phaseA_probe3.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=60):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "ls -la /proc/tm/; cat /proc/tm/shell",
    "echo h > /proc/tm/shell; echo RC=$?; cat /proc/tm/shell",
    "echo jiffies > /proc/tm/shell; echo RC=$?; cat /proc/tm/shell",
    "echo -a jiffies > /proc/tm/shell; echo RC=$?; cat /proc/tm/shell",
    "cat /proc/kallsyms | grep -iE 'key|hardcode|scramble|otp|efuse' | grep -viE '\\[(mtlk|mac80211|ieee80211|cfg80211|compat|mtlkroot)' | sed -n '1,120p'",
    "cat /proc/kallsyms | grep -iE 'AES|aes_' | sed -n '1,60p'",
    "cat /proc/kallsyms | grep -iE ' (jiffies|init_task|init_cred|sys_call_table|init_mm)$'",
]

t = login(HOST, 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    txt = r.decode('latin1', 'replace')
    buf.append('===CMD %s===\n%s\n' % (c, txt))
    print('done:', c[:70], flush=True)
t.close()

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT, os.path.getsize(OUT))
