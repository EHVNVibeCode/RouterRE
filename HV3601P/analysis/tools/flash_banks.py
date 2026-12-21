import sys, os, re, hashlib, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from make_mtd_writer import build

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'flash_banks.txt')

BLK = 0x20000
GO = '--go' in sys.argv
FAST = '--fast' in sys.argv

ALL_JOBS = [
    # name, abs offset, payload file
    ('blkA', 0x1A80000, 'block129_cipher.bin'),
    ('hdrA', 0x1AA0000, 'payload_hdrA_full.bin'),
    ('blkB', 0x3880000, 'block129_cipher.bin'),
    ('hdrB', 0x38A0000, 'payload_hdrB_full.bin'),
    # khoi phuc bank A ve nguyen goc
    ('A_blk_restore', 0x1A80000, 'block129_cipher_orig.bin'),
    ('A_hdr_restore', 0x1AA0000, 'hdrblockA_full.bin'),
    # CRC-neutral: chi ghi block129, KHONG ghi header
    ('blkA_neutral', 0x1A80000, 'block129_cipher_crcneutral.bin'),
]

sel = None
for a in sys.argv[1:]:
    if a.startswith('--jobs='):
        sel = [s.strip() for s in a.split('=', 1)[1].split(',') if s.strip()]
JOBS = [j for j in ALL_JOBS if (sel is None or j[0] in sel)]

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
    return t.read_until([b'__MK__'], idle=0.5, total=total)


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
    r = run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s" % (off, n, dev), total=total)
    return parse_hex(r)


def push_batched(t, data, remote, chunk=400, batch=8):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    nb = (len(pieces) + batch - 1) // batch
    for b in range(0, len(pieces), batch):
        lines = []
        for j, p in enumerate(pieces[b:b + batch]):
            idx = b + j
            esc = ''.join('\\%03o' % x for x in p)
            redir = '>' if idx == 0 else '>>'
            lines.append("printf '" + esc + "' " + redir + " " + remote)
        mk = '__B%d__' % b
        lines.append("echo __B''%d__" % b)
        t.send('\n'.join(lines) + '\n')
        r = t.read_until([mk.encode()], idle=0.8, total=240)
        if mk.encode() not in r:
            raise RuntimeError('batch %d/%d marker missing' % (b // batch + 1, nb))
        print('    batch %d/%d' % (b // batch + 1, nb), flush=True)
    return len(pieces)


def load(name):
    return open(os.path.join(OUT, name), 'rb').read()


t = login(HOST, 'admin', 'admin')
try:
    log('== PREFLIGHT ==')
    log('mode: %s' % ('GO (se ghi flash)' if GO else 'preflight only'))
    pre = {}
    for name, abs_, pf in ([] if FAST else JOBS):
        exp = load(pf)
        p = os.path.join(OUT, 'pre_%s.bin' % name)
        b = read_bytes(t, '/dev/mtd0', abs_, BLK)
        pre[name] = b
        log('  %s @0x%08x read=%d sha256=%s' % (name, abs_, len(b), hashlib.sha256(b).hexdigest()))
        if name.startswith('blk'):
            corig = load('block129_cipher_orig.bin')
            log('    == cipher_orig129 : %s' % (b == corig))
            log('    == cipher_patched: %s (ky vong False truoc khi ghi)' % (b == exp))
            d = [i for i in range(len(b)) if b[i] != corig[i]]
            log('    diff vs cipher_orig: %d bytes %s' % (len(d), ('range 0x%x..0x%x' % (d[0], d[-1])) if d else ''))
            open(p.replace('pre_', 'prechk_'), 'wb').write(b)
        else:
            log('    == payload: %s' % (b == exp))
            d = [i for i in range(min(len(b), len(exp))) if b[i] != exp[i]]
            log('    diff vs payload: %d bytes %s' % (len(d), [hex(x) for x in d[:12]]))

    # so sanh header hien tai voi ban da luu
    ha = load('hdrblockA_full.bin')
    hb = load('hdrblockB_full.bin')
    if 'hdrA' in pre:
        log('  hdrA on-device == saved: %s' % (pre['hdrA'] == ha))
    if 'hdrB' in pre:
        log('  hdrB on-device == saved: %s' % (pre['hdrB'] == hb))
    if 'hdrA' in pre and 'hdrB' in pre:
        log('  hdrA tail == hdrB tail: %s' % (pre['hdrA'][0x200:] == pre['hdrB'][0x200:]))

    if not GO:
        log('\nPREFLIGHT XONG - chua ghi gi. Them --go de thuc thi.')
        raise SystemExit(0)

    # build ELFs
    log('\n== BUILD ELF ==')
    jobs = []
    for name, abs_, pf in JOBS:
        payload = load(pf)
        elf, n = build(payload, abs_, '/dev/mtd0', do_erase=True, erase_len=BLK, do_write=True)
        jobs.append((name, abs_, pf, payload, elf))
        log('  %s off=0x%08x payload=%d elf=%d' % (name, abs_, len(payload), len(elf)))

    # push all first, verify pullback
    log('\n== PUSH + PULLBACK VERIFY ==')
    for name, abs_, pf, payload, elf in jobs:
        remote = '/tmp/f_%s' % name
        t0 = time.time()
        log('  push %s (%d bytes) -> %s' % (name, len(elf), remote))
        push_batched(t, elf, remote)
        back = read_bytes(t, remote, 0, len(elf), total=900)
        ok = back == elf
        log('    pullback=%d match=%s sha256=%s (%.1fs)' % (
            len(back), ok, hashlib.sha256(back).hexdigest(), time.time() - t0))
        if not ok:
            raise SystemExit('PULLBACK MISMATCH %s - dung' % name)

    # flash
    log('\n== FLASH ==')
    for name, abs_, pf, payload, elf in jobs:
        remote = '/tmp/f_%s' % name
        log('  write %s -> /dev/mtd0 @0x%08x' % (name, abs_))
        r = run_m(t, "chmod 755 %s; sync; %s; echo WRET=$?; sync" % (remote, remote), total=900)
        log(txt(r).strip())
        got = read_bytes(t, '/dev/mtd0', abs_, BLK)
        ok = got == payload
        log('    readback=%d match=%s sha256=%s' % (len(got), ok, hashlib.sha256(got).hexdigest()))
        if not ok:
            d = [i for i in range(min(len(got), len(payload))) if got[i] != payload[i]]
            log('    DIFF %d bytes first %s' % (len(d), [hex(x) for x in d[:16]]))
            raise SystemExit('VERIFY FAILED %s' % name)

    log('\n== POST: plaintext /dev/mtd8 (bank B rootfs) ==')
    plain = load('block129_plain.bin')
    m8 = read_bytes(t, '/dev/mtd8', 0x1020000, BLK)
    log('  len=%d match_patched_plain=%s sha256=%s' % (len(m8), m8 == plain, hashlib.sha256(m8).hexdigest()))
    node = read_bytes(t, '/dev/mtd8', 0x103c308, 48)
    log('  node @0x103c308: ' + node.hex(' '))
    log('  node == patched: %s' % (node == plain[0x1C308:0x1C308 + 48]))

    log('\n== POST: header CRC checks ==')
    for name, abs_ in [('A', 0x1AA0000), ('B', 0x38A0000)]:
        h = read_bytes(t, '/dev/mtd0', abs_, 0x200)
        log('  %s @0x48=0x%08x @0x1fc=0x%08x' % (
            name, int.from_bytes(h[0x48:0x4c], 'little'), int.from_bytes(h[0x1fc:0x200], 'little')))

    log('\nALL FLASH WRITES OK')
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
