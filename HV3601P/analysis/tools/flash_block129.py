import sys, os, re, hashlib, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from make_mtd_writer import build

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'flash_block129.txt')

CIPHER = open(os.path.join(OUT, 'block129_cipher.bin'), 'rb').read()
PLAIN = open(os.path.join(OUT, 'block129_plain.bin'), 'rb').read()
ABS = 0x1A80000          # 0xA60000 + 129*0x20000
REL = 0x1020000
assert len(CIPHER) == len(PLAIN) == 0x20000

ELF, _ = build(CIPHER, ABS, '/dev/mtd0', do_erase=True, erase_len=0x20000, do_write=True)
REMOTE = '/tmp/p129'

buf = []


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


def read_bytes(t, dev, off, n, total=300):
    r = run_m(t, "hexdump -s $((%d)) -n %d -v -e '1/1 \"%%02x\"' %s" % (off, n, dev), total=total)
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
            raise RuntimeError('batch %d/%d marker missing (got %d bytes)' % (b // batch + 1, nb, len(r)))
        print('  batch %d/%d' % (b // batch + 1, nb), flush=True)
    return len(pieces)


log('ELF size=%d  cipher sha256=%s' % (len(ELF), hashlib.sha256(CIPHER).hexdigest()))
log('target ABS=0x%x  erase=0x20000  dev=/dev/mtd0  remote=%s' % (ABS, REMOTE))

t = login(HOST, 'admin', 'admin')
try:
    log('\n== pre-state mtd8 @0x1020000 first 64 ==')
    pre = read_bytes(t, '/dev/mtd8', REL, 64)
    log('  ' + pre.hex(' '))
    log('  == plain[:64]: %s' % (pre == PLAIN[:64]))

    log('\n== push ELF (%d bytes) ==' % len(ELF))
    t0 = time.time()
    n = push_batched(t, ELF, REMOTE)
    log('  pushed %d chunks in %.1fs' % (n, time.time() - t0))

    log(txt(run_m(t, "ls -l %s" % REMOTE)))

    log('\n== pull back ELF and verify ==')
    back = read_bytes(t, REMOTE, 0, len(ELF), total=600)
    log('  back=%d  match=%s  sha256=%s' % (len(back), back == ELF, hashlib.sha256(back).hexdigest()))
    if back != ELF:
        raise SystemExit('PULLBACK MISMATCH - khong chay')

    log('\n== FLASH: erase + write block129 ==')
    r = run_m(t, "chmod 755 %s; sync; %s; echo WRET=$?; sync" % (REMOTE, REMOTE), total=600)
    log(txt(r))

    log('\n== verify ciphertext via /dev/mtd0 ==')
    got_c = read_bytes(t, '/dev/mtd0', ABS, 0x20000, total=600)
    log('  len=%d match=%s sha256=%s' % (len(got_c), got_c == CIPHER, hashlib.sha256(got_c).hexdigest()))

    log('\n== verify plaintext via /dev/mtd8 (decrypt path) ==')
    got_p = read_bytes(t, '/dev/mtd8', REL, 0x20000, total=600)
    log('  len=%d match=%s sha256=%s' % (len(got_p), got_p == PLAIN, hashlib.sha256(got_p).hexdigest()))

    log('\n== inittab node @0x103c308 via /dev/mtd8 ==')
    node = read_bytes(t, '/dev/mtd8', 0x103c308, 48)
    log('  ' + node.hex(' '))
    log('  match patched: %s' % (node == PLAIN[0x1C308:0x1C308 + 48]))

    ok = (got_c == CIPHER and got_p == PLAIN)
    log('\nRESULT: %s' % ('FLASH OK - block129 da duoc ghi dung' if ok else 'FAILED'))
    if not ok:
        raise SystemExit(2)
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
