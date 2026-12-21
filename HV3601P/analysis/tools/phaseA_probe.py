import sys, os, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\phaseA_probe.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=90):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "id; uname -a; cat /proc/version",
    "cat /proc/cmdline; cat /proc/mtd",
    "lsmod; cat /proc/modules",
    "cat /proc/crypto",
    "ls /sys/kernel/debug/ 2>&1; ls /sys/kernel/debug/mtd 2>&1; ls /sys/kernel/debug/nand 2>&1",
    "cat /proc/iomem",
    "ls -l /dev/mem /dev/kmsg 2>&1; ls -l /proc/kcore 2>&1; cat /proc/sys/kernel/kptr_restrict",
    "cat /proc/config.gz 2>/dev/null | gzip -dc | grep -E 'CONFIG_(STRICT_DEVMEM|DEVMEM|KALLSYMS|PROC_KCORE|CRYPTO_ECB|CRYPTO_AES|CRYPTO_CBC|CRYPTO_XTS|CRYPTO_CTR|MTD_NAND_ZTE|MTD_NAND_DENALI|IO_STRICT_DEVMEM)'",
    "cat /proc/kallsyms | grep -icE 'aes|decrypt|crypt'",
    "cat /proc/kallsyms | grep -iE 'aes|decrypt' | sed -n '1,80p'",
    "cat /proc/kallsyms | grep -iE 'nand|mtd' | sed -n '1,60p'",
    "ls /sys/module | tr '\\n' ' '; echo",
    "cat /proc/partitions",
]

t = login(HOST, 'admin', 'admin')
buf = []
for c in cmds:
    r = run_m(t, c)
    txt = r.decode('latin1', 'replace')
    buf.append('===CMD %s===\n%s\n' % (c, txt))
    print('done:', c[:70], flush=True)
t.close()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT, os.path.getsize(OUT))
