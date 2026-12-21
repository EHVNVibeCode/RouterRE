import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\partition_info.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "hexdump -C -s 0x4062358 -n 0x600 /dev/mem",
    "hexdump -C -s 0x40696680 -n 0xA0 /dev/mem",
    "cat /proc/kallsyms | grep -iE ' (partition_info|ptPartition_info|pt_info|isOpenFW|zte_token|bootPara|gs_ztebootinfo|pdt_mem_size|zxic_mem_size|back_versioninfo|pdt_verinfo)$'",
    "cat /proc/kallsyms | grep -iE '\\b(zte_token|partition_info|isOpenFW)\\b'",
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
