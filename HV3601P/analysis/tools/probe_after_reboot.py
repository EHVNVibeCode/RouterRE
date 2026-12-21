import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


cmds = [
    "cat /proc/cmdline",
    "for i in 0 1 2 3 4 5 6 7 8 9 10 11; do o=$(cat /sys/class/mtd/mtd$i/offset 2>/dev/null); s=$(cat /sys/class/mtd/mtd$i/size 2>/dev/null); n=$(cat /sys/class/mtd/mtd$i/name 2>/dev/null); echo \"mtd$i off=$o size=$s name=$n\"; done",
    "cat /proc/partitions",
    "echo '--- mtd8 first 64'; hexdump -C -n 64 /dev/mtd8",
    "echo '--- mtd6 first 64'; hexdump -C -n 64 /dev/mtd6",
    "echo '--- mtd7 first 64'; hexdump -C -n 64 /dev/mtd7",
    "echo '--- mtd8 @0x0,0x103c000,0x103c308'; hexdump -C -s 0 -n 32 /dev/mtd8; hexdump -C -s $((0x103c000)) -n 32 /dev/mtd8; hexdump -C -s $((0x103c308)) -n 32 /dev/mtd8",
    "echo '--- search inittab inode 0x4850d4'; hexdump -C -s $((0x4850d4)) -n 64 /dev/mtd8",
    "echo '--- mtd0 at old abs block129 0x1a80000'; hexdump -C -s $((0x1a80000)) -n 32 /dev/mtd0",
    "echo '--- mtd0 at old rootfs start 0xa60000'; hexdump -C -s $((0xa60000)) -n 32 /dev/mtd0",
    "cat /proc/version; cat /proc/kallsyms | grep -w zte_token",
]
t = login(HOST, 'admin', 'admin')
for c in cmds:
    r = run_m(t, c)
    print('=== %s ===' % c)
    print(r.decode('latin1', 'replace'))
t.close()
