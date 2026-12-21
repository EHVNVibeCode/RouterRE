import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\probe_applets.txt'


def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


cmds = [
    "ls -l /dev/root /dev/mtd8 /dev/mtdblock8 2>&1",
    "cat /proc/tm/shell 2>&1 | head -c 200; echo",
    "ls -l /proc/tm 2>&1",
    "cat /proc/sys/kernel/kptr_restrict 2>&1",
    "grep -c ' SyS_mount\\| sys_mount\\| call_usermodehelper' /proc/kallsyms 2>&1",
    "busybox --list 2>&1 | tr '\\n' ' '",
    "busybox printf 'A\\101\\000B\\n' | hexdump -C 2>&1",
    "printf 'A\\101\\000B\\n' | hexdump -C 2>&1",
    "echo -e 'A\\101\\000B' | hexdump -C 2>&1",
    "which printf xxd od base64 uudecode hexdump 2>&1",
    "df 2>&1",
    "cat /proc/kallsyms 2>&1 | grep -w 'SyS_mount\\|ksys_mount\\|mount_root' | head -20",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    buf.append('===CMD %s===\n%s\n' % (c, r.decode('latin1', 'replace')))
    print('done:', c[:60], flush=True)
t.close()
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT)
