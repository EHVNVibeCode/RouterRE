import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\phaseA_probe4.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=90):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "ls -la /proc/device-tree 2>&1; ls -la /sys/firmware/devicetree/base 2>&1",
    "find /proc/device-tree -maxdepth 3 2>/dev/null | sed -n '1,200p'",
    "find /sys/firmware/devicetree/base -maxdepth 3 2>/dev/null | sed -n '1,200p'",
    "ls /sys/bus/platform/devices 2>&1; echo ---; ls /sys/bus/platform/drivers 2>&1",
    "find /sys/firmware/devicetree/base -iname '*crypto*' -o -iname '*spi*' -o -iname '*nand*' -o -iname '*sec*' 2>/dev/null | sed -n '1,120p'",
    "hexdump -C -s 0x94406000 -n 512 /dev/mem",
    "hexdump -C -s 0x94400000 -n 256 /dev/mem",
    "cat /proc/kallsyms | grep -iE 'zx_|zte_|spifc|cipher|crypto|skcipher|secure|sec_|otp|efuse|key' | grep -viE '\\[(mtlk|mac80211|ieee80211|cfg80211|compat|mtlkroot)' | sed -n '1,200p'",
    "ls -la /sys/class/ 2>&1; echo ---; ls /sys/kernel/debug 2>&1",
    "cat /proc/devices; echo ---; cat /proc/misc",
    "which devmem2; devmem2 0x94406000 w 2>&1",
    "cat /proc/device-tree/model 2>&1; echo; cat /proc/device-tree/compatible 2>&1; echo",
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
