import sys, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

OUT = r'Z:\VMShare\Router\analysis\notes\spifc_regs.txt'
HOST = '192.168.22.253'


def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


cmds = []

# device-tree props (binary -> hexdump)
for node in ['spifc@94406000', 'nand@00d80000']:
    base = '/sys/firmware/devicetree/base/soc/' + node
    for prop in ['reg', 'reg-names', 'compatible', 'interrupts', 'status']:
        cmds.append("echo '--- %s/%s'; hexdump -C %s/%s 2>&1" % (node, prop, base, prop))

# register dump: 0x94406000 .. 0x94406100 (64 words)
regs = " ".join(str(0x94406000 + 4 * i) for i in range(64))
cmds.append("for a in %s; do echo -n \"$a \"; devmem2 $a w 2>&1 | grep -i 'Value at' ; done" % regs)

# 0x94406100..0x94406200
regs = " ".join(str(0x94406100 + 4 * i) for i in range(64))
cmds.append("for a in %s; do echo -n \"$a \"; devmem2 $a w 2>&1 | grep -i 'Value at' ; done" % regs)

# debugfs
cmds.append("cat /sys/kernel/debug/clk/clk_summary 2>&1 | sed -n '1,80p'")
cmds.append("ls -la /sys/kernel/debug/regmap 2>&1; find /sys/kernel/debug/regmap -maxdepth 2 2>/dev/null | sed -n '1,80p'")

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
