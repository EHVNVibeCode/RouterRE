import sys, os, time
sys.path.insert(0, r'C:\Users\EHVN\AppData\Local\Temp\opencode')
from tnclient import login, run

OUT = r'Z:\VMShare\Router\router_live\recon.txt'

cmds = [
    "cat /proc/mtd",
    "cat /proc/partitions",
    "cat /proc/mounts",
    "mount",
    "df -h",
    "cat /proc/cmdline",
    "cat /proc/version",
    "cat /proc/filesystems",
    "ls -la /",
    "ls -la /etc",
    "cat /etc/inittab",
    "ls -la /etc/init.d",
    "ls -la /dev | head -n 80",
    "ls -la /dev/mtd*",
    "ifconfig -a",
    "cat /proc/net/arp",
    "cat /proc/net/route",
    "cat /proc/net/tcp",
    "for t in tftp nc ncat wget curl ftpput ftpget base64 tar gzip dd mtd_debug flash_erase insmod nc.traditional; do command -v $t >/dev/null 2>&1 && echo HAVE:$t || echo MISS:$t; done",
    "ls -la /bin /sbin /usr/bin /usr/sbin 2>/dev/null",
    "ls -la /data /var /tmp /mnt /media /opt /root 2>/dev/null",
    "ps",
    "cat /proc/cpuinfo",
    "cat /proc/meminfo | head -n 5",
    "ls -la /lib/modules 2>/dev/null",
    "uname -a",
]

t = login('192.168.22.253', 'admin', 'admin')
buf = []
buf.append('===BANNER===\n' + t.banner.decode('latin1', 'replace') + '\n')
for c in cmds:
    r = run(t, c)
    # strip the echoed command line and prompt noise, keep as-is for fidelity
    buf.append('\n===CMD %s===\n' % c)
    buf.append(r.decode('latin1', 'replace'))
    print('done:', c, flush=True)
t.close()

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(buf))
print('WROTE', OUT, os.path.getsize(OUT))
