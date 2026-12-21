import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'after_A_state.txt')
buf = []

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
except Exception:
    pass


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=240):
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


def read_bytes(t, dev, off, n, total=600):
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
    h = read_bytes(t, '/dev/mtd0', 0x1AA0000, 0x200)
    open(os.path.join(OUT, 'after_A_hdrA.bin'), 'wb').write(h)
    dump('hdrA now', h)
    exp = open(os.path.join(OUT, 'headerA_patched.bin'), 'rb').read()
    log('hdrA now == headerA_patched: %s' % (h == exp))
    if h != exp:
        log('diff: %s' % [hex(i) for i in range(0x200) if h[i] != exp[i]])

    b = read_bytes(t, '/dev/mtd0', 0x1A80000 + 0x1C300, 64)
    log('blkA node cipher @0x1A80000+0x1C300: ' + b.hex(' '))
    p = open(os.path.join(OUT, 'block129_cipher.bin'), 'rb').read()
    log('  == patched cipher: %s' % (b == p[0x1C300:0x1C340]))

    env = read_bytes(t, '/dev/mtd0', 0xC0000, 0x300)
    open(os.path.join(OUT, 'after_A_env.bin'), 'wb').write(env)
    s = env.split(b'\x00')
    log('=== env strings ===')
    for x in s:
        if b'=' in x:
            log('  ' + x.decode('latin1', 'replace'))

    log('\n=== /proc/zte/verinfo files ===')
    log(txt(run_m(t, "for f in /proc/zte/verinfo/*; do echo \"--- $f\"; cat $f; echo; done", total=180)))

    log('\n=== mtd6/7/8 sysfs ===')
    log(txt(run_m(t, "for i in 6 7 8; do echo -n \"mtd$i off=\"; cat /sys/class/mtd/mtd$i/offset; echo -n \" size=\"; cat /sys/class/mtd/mtd$i/size; done")))

    log('\n=== so sanh kernel A/B hien tai ===')
    ka = read_bytes(t, '/dev/mtd0', 0x700000, 64)
    kb = read_bytes(t, '/dev/mtd0', 0x2500000, 64)
    log('  kernel A: ' + ka.hex(' '))
    log('  kernel B: ' + kb.hex(' '))
    log('  A==B: %s' % (ka == kb))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
