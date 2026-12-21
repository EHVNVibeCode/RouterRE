import sys, os, re, hashlib
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
OUT = r'Z:\VMShare\Router\analysis\out'
LOG = r'Z:\VMShare\Router\analysis\notes\final_check.txt'
buf = []
def log(s):
    print(s, flush=True); buf.append(s + '\n')
def run_m(t, cmd, total=200):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)
def txt(rb):
    s = rb.decode('latin1', 'replace'); i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s
def parse_hex(rb):
    s = txt(rb).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n')
                 if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    return bytes.fromhex(hx) if hx else b''
def read(t, dev, off, n, total=900):
    return parse_hex(run_m(t, "hexdump -s $((%d)) -n %d -v -e '16/1 \"%%02x\" \"\\n\"' %s"
                       % (off, n, dev), total=total))

ref_blk = open(os.path.join(OUT, 'block129_cipher_crcneutral.bin'), 'rb').read()
ref_hdr = open(os.path.join(OUT, 'hdrblockA_full.bin'), 'rb').read()[:0x200]

t = login(HOST, 'admin', 'admin')
try:
    log('=== final state check ===')
    blk = read(t, '/dev/mtd8', 0x1020000, 0x20000)
    log('block129 readback len=%d sha=%s' % (len(blk), hashlib.sha256(blk).hexdigest()))
    log('block129 == crcneutral : %s' % (blk == ref_blk))
    hdr = read(t, '/dev/mtd0', 0x1AA0000, 0x200)
    log('headerA   readback len=%d sha=%s' % (len(hdr), hashlib.sha256(hdr).hexdigest()))
    log('headerA   == original  : %s' % (hdr == ref_hdr))
    if len(hdr) >= 0x200:
        log('headerA @0x48=0x%08x @0x1fc=0x%08x' %
            (int.from_bytes(hdr[0x48:0x4c], 'little'),
             int.from_bytes(hdr[0x1fc:0x200], 'little')))
    for c in ["cat /proc/cmdline", "cat /proc/uptime",
              "cat /etc/inittab", "cat /usercfg/boot.log",
              "ls -l /usercfg/boot.sh /usercfg/boot.log"]:
        log('\n=== %s ===' % c)
        log(txt(run_m(t, c)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
