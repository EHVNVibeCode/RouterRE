import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\key_symbol.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "cat /proc/kallsyms | awk '$1<=\"c0696a0\"{l=$0} END{print l}'",
    "cat /proc/kallsyms | awk '$1>\"c0696a0\"{print; exit}'",
    "cat /proc/kallsyms | awk '$1>=\"c069600\" && $1<=\"c069800\"'",
    "cat /proc/kallsyms | grep -iE ' [dDbBrR] .*(aes|crypt|key|rootfs|encrypt|decrypt|scramble)' | grep -viE '\\[(mtlk|mac80211|ieee80211|cfg80211|compat|mtlkroot)' | sed -n '1,200p'",
    "cat /proc/kallsyms | grep -iE ' [tT] .*(mtd|nand|spifc|partition|rootfs)' | sed -n '1,200p'",
    "cat /proc/kallsyms | grep -iE 'AES_(set|encrypt|decrypt)' ",
    "cat /proc/kallsyms | grep -iE ' [dDbB] .*' | wc -l",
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
