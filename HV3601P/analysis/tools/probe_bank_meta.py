import sys, os, re
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'bank_meta_probe.txt')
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


def dump(label, b):
    log('=== %s (%d bytes) ===' % (label, len(b)))
    for o in range(0, len(b), 16):
        seg = b[o:o + 16]
        asc = ''.join(chr(c) if 32 <= c < 127 else '.' for c in seg)
        log('  %08x  %-47s  %s' % (o, seg.hex(' '), asc))


t = login(HOST, 'admin', 'admin')
try:
    a = read_bytes(t, '/dev/mtd0', 0x1AA0000, 512)
    b = read_bytes(t, '/dev/mtd0', 0x38A0000, 512)
    open(os.path.join(OUT, 'bankA_meta_0x1AA0000.bin'), 'wb').write(a)
    open(os.path.join(OUT, 'bankB_meta_0x38A0000.bin'), 'wb').write(b)
    dump('bank A meta @0x1AA0000', a)
    dump('bank B meta @0x38A0000', b)
    log('A==B: %s' % (a == b))
    if a != b:
        d = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
        log('diff: %d bytes, first %s' % (len(d), [hex(x) for x in d[:20]]))
    # xem phia truoc meta (cuoi rootfs)
    pa = read_bytes(t, '/dev/mtd0', 0x1A9FF00, 256)
    pb = read_bytes(t, '/dev/mtd0', 0x389FF00, 256)
    dump('bank A tail @0x1A9FF00', pa)
    dump('bank B tail @0x389FF00', pb)
    log('tail A==B: %s' % (pa == pb))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
