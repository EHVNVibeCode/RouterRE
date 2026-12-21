import sys, os, time, re
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST, USER, PW = '192.168.22.253', 'admin', 'admin'
OUT = r'Z:\VMShare\Router\analysis\out\kernel_data.bin'

PHYS = 0x4064e000
SIZE = 0x241000          # __bss_stop 0x4088afe8
CHUNK = 0x40000          # 256 KB


def run_m(t, cmd, total=600):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


def parse_hex(rb):
    txt = rb.decode('latin1', 'replace')
    i = txt.rfind('__MK__')
    if i < 0:
        raise RuntimeError('marker not found len=%d' % len(txt))
    before = txt[:i].replace('\r', '')
    # hexdump -v -e '1/1 "%02x"' produces one long hex string per line
    lines = [l.strip() for l in before.split('\n')]
    hexs = ''.join(l for l in lines if l and re.fullmatch(r'[0-9a-fA-F]+', l))
    return bytes.fromhex(hexs) if hexs else b''


t = login(HOST, USER, PW)
data = bytearray()
off = 0
t0 = time.time()
while off < SIZE:
    n = min(CHUNK, SIZE - off)
    got = None
    for attempt in range(6):
        try:
            r = run_m(t, "hexdump -s %d -n %d -v -e '1/1 \"%%02x\"' /dev/mem" % (PHYS + off, n))
            b = parse_hex(r)
            if len(b) == n:
                got = b
                break
            print('  retry off=0x%x got %d want %d' % (off, len(b), n), flush=True)
        except Exception as e:
            print('  err', e, flush=True)
        time.sleep(0.3)
    if got is None:
        raise SystemExit('FAILED at off=0x%x' % off)
    data += got
    off += n
    el = time.time() - t0
    print('  %8d/%8d  %.0f KB/s' % (off, SIZE, (off / 1024) / max(.001, el)), flush=True)
t.close()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'wb') as f:
    f.write(data)
print('WROTE', OUT, len(data), 'sha256', __import__('hashlib').sha256(data).hexdigest()[:16])
