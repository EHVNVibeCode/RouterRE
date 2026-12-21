import sys, os, time, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from make_mtd_writer import build

HOST = '192.168.22.253'
LOG = r'Z:\VMShare\Router\analysis\notes\mtd0_write_test.txt'
OUT = r'Z:\VMShare\Router\analysis\out'
BASE = r'Z:\VMShare\Router'

buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=240):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


def parse_hex(rb):
    txt = rb.decode('latin1', 'replace')
    i = txt.rfind('__MK__')
    before = (txt[:i] if i >= 0 else txt).replace('\r', '')
    hexs = ''.join(l.strip() for l in before.split('\n')
                   if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hexs) if hexs else b''


def read_bytes(t, dev, off, n):
    r = run_m(t, "hexdump -s $((%d)) -n %d -v -e '1/1 \"%%02x\"' %s" % (off, n, dev))
    return parse_hex(r)


def push(t, data, remote, chunk=400):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    for i, p in enumerate(pieces):
        esc = ''.join('\\%03o' % b for b in p)
        redir = '>' if i == 0 else '>>'
        run_m(t, "printf '" + esc + "' " + redir + " " + remote)
    return len(pieces)


def run_elf(t, elf, remote, label):
    n = push(t, elf, remote)
    r = run_m(t, "chmod 755 %s; %s; echo WRET=$?" % (remote, remote))
    txt = r.decode('latin1', 'replace')
    log('  [%s] pushed %d chunks, elf=%d B' % (label, n, len(elf)))
    for line in txt.split('\n'):
        if 'WRET=' in line or 'error' in line.lower() or 'denied' in line.lower():
            log('    ' + line.strip())


t = login(HOST, 'admin', 'admin')
try:
    # ---------- 0. baseline ----------
    log('== baseline mtd0 @0x4400000 ==')
    b0 = read_bytes(t, '/dev/mtd0', 0x4400000, 64)
    log('  mtd0  : ' + b0.hex(' '))
    b1 = read_bytes(t, '/dev/mtd11', 0x100000, 64)
    log('  mtd11 : ' + b1.hex(' '))

    pattern = bytes((i * 37 + 0x5A) & 0xFF for i in range(2048))

    # ---------- 1. write-only via mtd0 ----------
    log('\n== test 1: write 2048B pattern via /dev/mtd0 (no erase) @0x4400000 ==')
    elf, _ = build(pattern, 0x4400000, '/dev/mtd0', do_erase=False, do_write=True)
    run_elf(t, elf, '/tmp/w0a', 'write-only')
    r0 = read_bytes(t, '/dev/mtd0', 0x4400000, 64)
    r1 = read_bytes(t, '/dev/mtd11', 0x100000, 64)
    log('  mtd0  : ' + r0.hex(' '))
    log('  mtd11 : ' + r1.hex(' '))
    log('  mtd0 match  : %s' % (r0 == pattern[:64]))
    log('  mtd11 match : %s' % (r1 == pattern[:64]))
    log('  mtd11==mtd0 : %s' % (r1 == r0))

    # ---------- 2. erase-only via mtd0 ----------
    log('\n== test 2: MEMERASE 0x20000 via /dev/mtd0 @0x4400000 ==')
    elf, _ = build(b'', 0x4400000, '/dev/mtd0', do_erase=True, erase_len=0x20000, do_write=False)
    run_elf(t, elf, '/tmp/e0a', 'erase-only')
    e0 = read_bytes(t, '/dev/mtd0', 0x4400000, 64)
    e1 = read_bytes(t, '/dev/mtd11', 0x100000, 64)
    log('  mtd0  : ' + e0.hex(' '))
    log('  mtd11 : ' + e1.hex(' '))
    log('  erased (mtd0 all FF): %s' % (e0 == b'\xff' * 64))
    log('  erased (mtd11 all FF): %s' % (e1 == b'\xff' * 64))

    # ---------- 3. erase + write via mtd0 ----------
    log('\n== test 3: MEMERASE + write 2048B via /dev/mtd0 @0x4400000 ==')
    elf, _ = build(pattern, 0x4400000, '/dev/mtd0', do_erase=True, erase_len=0x20000, do_write=True)
    run_elf(t, elf, '/tmp/ew0a', 'erase+write')
    w0 = read_bytes(t, '/dev/mtd0', 0x4400000, 64)
    w1 = read_bytes(t, '/dev/mtd11', 0x100000, 64)
    log('  mtd0  : ' + w0.hex(' '))
    log('  mtd11 : ' + w1.hex(' '))
    log('  mtd0 match  : %s' % (w0 == pattern[:64]))
    log('  mtd11 match : %s' % (w1 == pattern[:64]))
    log('  mtd11==mtd0 : %s' % (w1 == w0))

    # ---------- 4. crypto model check on block129 ----------
    log('\n== test 4: kiem tra ciphertext block129 tren thiet bi ==')
    dev128k = read_bytes(t, '/dev/mtd0', 0x1A80000, 0x20000)
    open(os.path.join(OUT, 'device_block129_cipher.bin'), 'wb').write(dev128k)
    log('  read %d bytes from mtd0 @0x1A80000 -> device_block129_cipher.bin' % len(dev128k))
    log('  sha256 ' + hashlib.sha256(dev128k).hexdigest())

    orig = open(os.path.join(BASE, 'router_live', 'mtd8_rootfs.bin'), 'rb').read()
    pat = open(os.path.join(OUT, 'mtd8_rootfs_patched.bin'), 'rb').read()
    ob = orig[129 * 0x20000:130 * 0x20000]
    pb = pat[129 * 0x20000:130 * 0x20000]
    from Crypto.Cipher import AES
    key = bytes.fromhex('48563336303150396164393233623836')
    c = AES.new(key, AES.MODE_ECB)
    co = c.encrypt(ob)
    cp = c.encrypt(pb)
    log('  local AES(orig block129) sha %s' % hashlib.sha256(co).hexdigest())
    log('  local AES(patch block129) sha %s' % hashlib.sha256(cp).hexdigest())
    log('  device == AES(orig) : %s' % (dev128k == co))
    log('  device == AES(patch): %s' % (dev128k == cp))
    nd = sum(1 for a, b in zip(dev128k, co) if a != b)
    log('  so byte device khac AES(orig): %d' % nd)
    if nd:
        idx = [i for i, (a, b) in enumerate(zip(dev128k, co)) if a != b]
        log('  vung khac: 0x%x .. 0x%x' % (idx[0], idx[-1]))
        # chia block 2048 de xem page nao khac
        pages = sorted(set(i // 2048 for i in idx))
        log('  page khac (trong block129): %s' % pages[:20])
        for p in pages[:6]:
            o = p * 2048
            log('    page %3d @rel0x%08x dev=%s' % (p, 0x1020000 + o, dev128k[o:o + 16].hex(' ')))
            log('                              aes=%s' % co[o:o + 16].hex(' '))

    # read qua mtd8 de so sanh plaintext
    log('\n  read /dev/mtd8 @0x1020000 (plaintext) ...')
    p8 = read_bytes(t, '/dev/mtd8', 0x1020000, 64)
    log('  mtd8 : ' + p8.hex(' '))
    log('  == orig plaintext block129[:64] : %s' % (p8 == ob[:64]))
    log('  == patch plaintext block129[:64]: %s' % (p8 == pb[:64]))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
