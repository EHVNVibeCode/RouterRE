import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'header_blocks_full.txt')
BLK = 0x20000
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


def read_bytes(t, dev, off, n, total=900):
    r = run_m(t, "hexdump -s $((%d)) -n %d -v -e '1/1 \"%%02x\"' %s" % (off, n, dev), total=total)
    return parse_hex(r)


def runs(data, minlen=16):
    out = []
    s = None
    e = -1
    for i, x in enumerate(data):
        if x != 0xff:
            if s is None:
                s = i
            e = i
        else:
            if s is not None:
                if e - s + 1 >= minlen:
                    out.append((s, e))
                s = None
    if s is not None and e - s + 1 >= minlen:
        out.append((s, e))
    return out


t = login(HOST, 'admin', 'admin')
try:
    for name, off in [('A', 0x1AA0000), ('B', 0x38A0000)]:
        log('== doc full block header %s @0x%x (%d bytes) ==' % (name, off, BLK))
        b = read_bytes(t, '/dev/mtd0', off, BLK)
        p = os.path.join(OUT, 'hdrblock%s_full.bin' % name)
        open(p, 'wb').write(b)
        log('  read=%d sha256=%s saved=%s' % (len(b), hashlib.sha256(b).hexdigest(), os.path.basename(p)))
        meta = open(os.path.join(OUT, 'bank%s_meta_now.bin' % name), 'rb').read()[:0x200]
        log('  first 0x200 == meta_now: %s' % (b[:0x200] == meta))
        log('  non-FF bytes total=%d (%.3f%%)' % (sum(1 for x in b if x != 0xff), 100.0 * sum(1 for x in b if x != 0xff) / len(b)))
        rr = runs(b, 16)
        log('  non-FF runs(>=16) = %d' % len(rr))
        for s, e in rr[:40]:
            log('    @0x%06x..0x%06x len=%d  %s' % (s, e, e - s + 1, b[s:s + 24].hex(' ')))
        if len(rr) > 40:
            log('    ... (%d more)' % (len(rr) - 40))
        # vung sau 0x200: co phai lap lai AES(FF)?
        aesff = bytes.fromhex('82eefcf228513cdbff59e4e8c4a2a75a')
        tail = b[BLK - 16:]
        log('  tail16 = %s  == AES(FF): %s' % (tail.hex(' '), tail == aesff))
        # dem so lan xuat hien AES(FF) trong ca block
        cnt = 0
        st = 0
        while True:
            i = b.find(aesff, st)
            if i < 0:
                break
            cnt += 1
            st = i + 1
        log('  AES(FF) occurrences: %d' % cnt)
        # kiem tra vung 0x200.. co giong nhau giua A/B sau nay
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
