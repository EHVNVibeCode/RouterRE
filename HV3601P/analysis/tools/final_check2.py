import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
from Crypto.Cipher import AES

OUT = r'Z:\VMShare\Router\analysis\out'
KEY = b'HV3601P9ad923b86'

def run(t, c, total=900):
    t.send(c + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)

def txt(rb):
    s = rb.decode('latin1', 'replace'); i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s

def ph(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''

def rd(t, dev, off, n):
    cmd = "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s" % (off, n, dev)
    return ph(run(t, cmd))

neutral = open(os.path.join(OUT, 'block129_cipher_crcneutral.bin'), 'rb').read()
neutral_plain = AES.new(KEY, AES.MODE_ECB).decrypt(neutral)

t = login('192.168.22.253', 'admin', 'admin')
try:
    c = rd(t, '/dev/mtd0', 0x1A80000, 0x20000)
    p = rd(t, '/dev/mtd8', 0x1020000, 0x20000)
    print('mtd0(raw cipher) len=%d sha=%s match=%s' % (len(c), hashlib.sha256(c).hexdigest(), c == neutral))
    print('mtd8(plaintext)  len=%d sha=%s match=%s' % (len(p), hashlib.sha256(p).hexdigest(), p == neutral_plain))
    print('neutral_plain sha=%s' % hashlib.sha256(neutral_plain).hexdigest())
    print('hook in plaintext:', b'::once:/bin/sh /usercfg/boot.sh' in p)
finally:
    t.close()
