import sys, os, re, hashlib, zlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from Crypto.Cipher import AES

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'verinfo_after_sync.txt')
KEY = bytes.fromhex('48563336303150396164393233623836')
aes = AES.new(KEY, AES.MODE_ECB)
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
    log('== versionstates (sau syn_version) ==')
    log(txt(run_m(t, "cat /proc/zte/verinfo/versionstates")))
    log('== bootVersion/softVersion/othersoftVersion ==')
    log(txt(run_m(t, "for f in bootVersion softVersion othersoftVersion otherbootVersion loadtype versionstates; do echo \"$f=$(cat /proc/zte/verinfo/$f)\"; done")))

    log('== header raw 1024B /proc/zte/verinfo/cspversionheader ==')
    hdr = read_bytes(t, '/proc/zte/verinfo/cspversionheader', 0, 1024)
    open(os.path.join(OUT, 'cspversionheader_now.bin'), 'wb').write(hdr)
    log('  read=%d' % len(hdr))

    log('== header A @0x1AA0000 / B @0x38A0000 ==')
    a = read_bytes(t, '/dev/mtd0', 0x1AA0000, 512)
    b = read_bytes(t, '/dev/mtd0', 0x38A0000, 512)
    open(os.path.join(OUT, 'bankA_meta_now.bin'), 'wb').write(a)
    open(os.path.join(OUT, 'bankB_meta_now.bin'), 'wb').write(b)
    log('  A==B: %s' % (a == b))
    d = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
    log('  diff count=%d first=%s' % (len(d), [hex(x) for x in d[:24]]))
    if hdr:
        log('  hdr[0:512]==A: %s' % (hdr[0:512] == a))
        log('  hdr[512:1024]==B: %s' % (hdr[512:1024] == b))
        log('  hdr[0:512]==B: %s' % (hdr[0:512] == b))
        log('  hdr[512:1024]==A: %s' % (hdr[512:1024] == a))

    log('== bank A block129 @0x1A80000 (sau sync, ky vong FF) ==')
    x = read_bytes(t, '/dev/mtd0', 0x1A80000, 64)
    log('  ' + x.hex(' '))
    log('  all FF: %s' % (x == b'\xff' * 64))

    log('== so sanh kernel A/B va rootfs A/B dau vung ==')
    ka = read_bytes(t, '/dev/mtd0', 0x700000, 32)
    kb = read_bytes(t, '/dev/mtd0', 0x2500000, 32)
    ra = read_bytes(t, '/dev/mtd0', 0xA60000, 32)
    rb_ = read_bytes(t, '/dev/mtd0', 0x2860000, 32)
    log('  kernel A: ' + ka.hex(' '))
    log('  kernel B: ' + kb.hex(' '))
    log('  A==B kernel: %s' % (ka == kb))
    log('  rootfs A: ' + ra.hex(' '))
    log('  rootfs B: ' + rb_.hex(' '))
    log('  A==B rootfs: %s' % (ra == rb_))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
