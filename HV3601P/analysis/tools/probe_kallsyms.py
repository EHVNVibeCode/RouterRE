import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.8, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


t = login('192.168.22.253', 'admin', 'admin')
try:
    print(txt(run_m(t, "grep -E 'mtd_add_partition|mtdchar_blkpg|mtd_del_partition|add_mtd_partitions|mtd_is_partition' /proc/kallsyms; echo ---; wc -l /proc/kallsyms")))
finally:
    t.close()
