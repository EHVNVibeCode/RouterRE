import sys, os, re
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\bankA_erased_probe.txt'
buf = []

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
except Exception:
    pass


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=180):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def parse_hex(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''


def read_bytes(t, dev, off, n, total=300):
    r = run_m(t, "hexdump -s $((%d)) -n %d -v -e '1/1 \"%%02x\"' %s" % (off, n, dev), total=total)
    return parse_hex(r)


t = login(HOST, 'admin', 'admin')
try:
    log('== bank A: cac moc tren /dev/mtd0 ==')
    pts = [0x700000, 0x700040, 0x800000, 0xA5FFF0, 0xA60000, 0xA60040, 0xA80000,
           0xB00000, 0xC00000, 0xE00000, 0x1000000, 0x1200000, 0x1500000,
           0x1800000, 0x1A00000, 0x1A80000, 0x1A9FFF0, 0x1AA0000, 0x1C00000,
           0x2000000, 0x2400000, 0x2500000, 0x2860000]
    for off in pts:
        rb = read_bytes(t, '/dev/mtd0', off, 32)
        nf = sum(1 for x in rb if x != 0xff)
        log('  @0x%08x nonFF=%2d  %s' % (off, nf, rb.hex(' ')))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
