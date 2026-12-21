import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\phaseA_probe2.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=90):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "cat /proc/kallsyms | grep -i 'zx_denali' | sed -n '1,80p'",
    "ls /sys/module/zx_denali_nand/ 2>&1; ls /sys/module/zx_denali_nand/sections 2>&1",
    "for f in /sys/module/zx_denali_nand/sections/*; do echo $f=$(cat $f); done 2>&1",
    "for f in /sys/module/zx_denali_nand/parameters/*; do echo $f=$(cat $f); done 2>&1",
    "cat /proc/kallsyms | grep -iE 'scramble|descramble|AES_decrypt|AES_encrypt|aes_decrypt|aes_encrypt'",
    "cat /proc/kallsyms | grep -iE ' _text$| _etext$| _sdata$| _edata$| __bss'",
    "hexdump -C -s 0x40000000 -n 64 /dev/mem",
    "hexdump -C -s 0x40008000 -n 64 /dev/mem",
    "cat /proc/kallsyms | grep -iE 'nand_read|nand_write|denali|spifc' | sed -n '1,80p'",
    "ls /sys/class/mtd/; for f in /sys/class/mtd/mtd8/*; do echo $f=$(cat $f 2>/dev/null); done 2>&1",
    "cat /proc/kallsyms | grep -iE 'mtdchar|mtd_read|mtdblock' | sed -n '1,40p'",
    "dmesg 2>&1 | sed -n '1,5p'; cat /proc/sys/kernel/dmesg_restrict 2>&1",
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
