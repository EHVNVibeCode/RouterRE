import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from Crypto.Cipher import AES

HOST = '192.168.22.253'
BASE = r'Z:\VMShare\Router'
OUT = os.path.join(BASE, 'analysis', 'out')
LOG = os.path.join(BASE, 'analysis', 'notes', 'bank_mechanism_probe.txt')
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
    # ---------- 1. env mtd1 tren thiet bi ----------
    log('== mtd1 @0xC0000 (env) tren thiet bi ==')
    env_now = read_bytes(t, '/dev/mtd1', 0xC0000, 0x300)
    env_dump = open(os.path.join(BASE, 'router_live', 'mtd1_Bootloader.bin'), 'rb').read()[0xC0000:0xC0300]
    log('  read=%d  identical_to_dump=%s' % (len(env_now), env_now == env_dump))
    if env_now != env_dump:
        for i in range(0x300):
            if env_now[i] != env_dump[i]:
                log('  first diff @0x%x now=%02x dump=%02x' % (0xC0000 + i, env_now[i], env_dump[i]))
                break
    # in strings trong vung env
    s = env_now.replace(b'\x00', b'\n').decode('latin1')
    for line in s.split('\n'):
        if '=' in line:
            log('    ' + line)

    # ---------- 2. mtd2 tag ----------
    log('\n== mtd2 @0 (tag) tren thiet bi ==')
    tag_now = read_bytes(t, '/dev/mtd2', 0, 0x2C0)
    tag_dump = open(os.path.join(BASE, 'router_live', 'mtd2_tag.bin'), 'rb').read()[0:0x2C0]
    log('  read=%d  identical_to_dump=%s' % (len(tag_now), tag_now == tag_dump))
    dif = [i for i in range(min(len(tag_now), len(tag_dump))) if tag_now[i] != tag_dump[i]]
    log('  diff bytes: %d %s' % (len(dif), [hex(x) for x in dif[:20]]))

    # ---------- 3. bank A patch con nguyen? ----------
    log('\n== bank A block129 @mtd0 0x1A80000 ==')
    cipher_exp = open(os.path.join(OUT, 'block129_cipher.bin'), 'rb').read()
    a_head = read_bytes(t, '/dev/mtd0', 0x1A80000, 64)
    a_tail = read_bytes(t, '/dev/mtd0', 0x1A80000 + 0x20000 - 64, 64)
    log('  head  : ' + a_head.hex(' '))
    log('  expect: ' + cipher_exp[:64].hex(' '))
    log('  head match : %s' % (a_head == cipher_exp[:64]))
    log('  tail match : %s' % (a_tail == cipher_exp[-64:]))

    # ---------- 4. AES cho bank B ----------
    log('\n== AES model bank B: mtd0 @0x2860000 vs mtd8 @0 ==')
    p = read_bytes(t, '/dev/mtd8', 0, 64)
    c = read_bytes(t, '/dev/mtd0', 0x2860000, 64)
    e = aes.encrypt(p)
    log('  plain mtd8 : ' + p.hex(' '))
    log('  cipher mtd0: ' + c.hex(' '))
    log('  AES(plain) : ' + e.hex(' '))
    log('  cipher == AES(plain): %s' % (c == e))

    # ---------- 5. so sanh bank B voi bank A goc o cac moc ----------
    log('\n== so sanh bank B (mtd8 hien tai) voi bank A goc (mtd8_rootfs.bin) ==')
    orig = open(os.path.join(BASE, 'router_live', 'mtd8_rootfs.bin'), 'rb').read()
    pts = [0x0, 0x200, 0x1000, 0x10000, 0x100000, 0x4850d4, 0x500000,
           0x800000, 0xA00000, 0xF00000, 0x1000000, 0x1020000, 0x103c308, 0x103fff0]
    for off in pts:
        rb = read_bytes(t, '/dev/mtd8', off, 32)
        ok = rb == orig[off:off + 32]
        log('  @0x%08x %s  %s' % (off, 'SAME' if ok else 'DIFF', rb.hex(' ')))

    # inittab node bank B
    log('\n== inittab node bank B @0x4850d4 ==')
    n = read_bytes(t, '/dev/mtd8', 0x4850d4, 64)
    log('  now   : ' + n.hex(' '))
    log('  orig  : ' + orig[0x4850d4:0x4850d4 + 64].hex(' '))
    log('  match : %s' % (n == orig[0x4850d4:0x4850d4 + 64]))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
