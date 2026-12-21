import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from Crypto.Cipher import AES

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'prewrite_header_verify.txt')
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


def dump(label, b):
    log('=== %s (%d bytes) ===' % (label, len(b)))
    for o in range(0, len(b), 16):
        seg = b[o:o + 16]
        asc = ''.join(chr(c) if 32 <= c < 127 else '.' for c in seg)
        log('  %08x  %-47s  %s' % (o, seg.hex(' '), asc))


t = login(HOST, 'admin', 'admin')
try:
    log('== block header B @0x38A0000 (0x1000) ==')
    hb = read_bytes(t, '/dev/mtd0', 0x38A0000, 0x1000)
    open(os.path.join(OUT, 'hdrblockB_head.bin'), 'wb').write(hb)
    dump('B header head', hb[:0x300])
    log('  B block non-FF beyond 0x200: %d' % sum(1 for x in hb[0x200:] if x != 0xff))
    log('== block header A @0x1AA0000 (0x1000) ==')
    ha = read_bytes(t, '/dev/mtd0', 0x1AA0000, 0x1000)
    open(os.path.join(OUT, 'hdrblockA_head.bin'), 'wb').write(ha)
    dump('A header head', ha[:0x300])
    log('  A block non-FF beyond 0x200: %d' % sum(1 for x in ha[0x200:] if x != 0xff))

    log('== sample sau 0x200 trong 2 block header ==')
    for base_ in [0x38A0000, 0x1AA0000]:
        for rel in [0x2000, 0x8000, 0x10000, 0x1F000]:
            x = read_bytes(t, '/dev/mtd0', base_ + rel, 16)
            log('  @0x%08x  %s  nonFF=%d' % (base_ + rel, x.hex(' '), sum(1 for c in x if c != 0xff)))

    log('== block129 tai 0x1C300 (A va B) ==')
    xa = read_bytes(t, '/dev/mtd0', 0x1A80000 + 0x1C300, 64)
    xb = read_bytes(t, '/dev/mtd0', 0x3880000 + 0x1C300, 64)
    log('  A: ' + xa.hex(' '))
    log('  B: ' + xb.hex(' '))
    log('  A==B: %s' % (xa == xb))
    orig = open(os.path.join(BASE, 'router_live', 'mtd8_rootfs.bin'), 'rb').read()
    pat = open(os.path.join(OUT, 'mtd8_rootfs_patched.bin'), 'rb').read()
    co = aes.encrypt(orig[0x1020000:0x1040000])
    cp = aes.encrypt(pat[0x1020000:0x1040000])
    log('  == AES(orig)[0x1C300:] : %s' % (xa == co[0x1C300:0x1C340]))
    log('  == AES(patch)[0x1C300:]: %s' % (xa == cp[0x1C300:0x1C340]))
    log('  orig plaintext @0x1C300: ' + orig[0x1020000 + 0x1C300:0x1020000 + 0x1C340].hex(' '))
    log('  pat  plaintext @0x1C300: ' + pat[0x1020000 + 0x1C300:0x1020000 + 0x1C340].hex(' '))

    log('== B plaintext @0x103c308 (mtd8) ==')
    p = read_bytes(t, '/dev/mtd8', 0x103c308, 32)
    log('  ' + p.hex(' '))
    log('  all FF: %s' % (p == b'\xff' * 32))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
