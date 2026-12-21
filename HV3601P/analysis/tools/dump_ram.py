import sys, re, os
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
OUT  = r'Z:\VMShare\Router\analysis\out'
LOG  = r'Z:\VMShare\Router\analysis\notes\ram_dump.txt'
buf = []

def log(s):
    print(s, flush=True); buf.append(s + '\n')

def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)

def txt(rb):
    s = rb.decode('latin1', 'replace'); i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s

def read_mem(t, addr, n, chunk=512):
    out = b''
    while len(out) < n:
        k = min(chunk, n - len(out))
        cmd = ("hexdump -s 0x%x -n %d -v -e '1/1 \"%%02x\"' /dev/mem" % (addr + len(out), k))
        r = run_m(t, cmd, total=240)
        s = txt(r).replace('\r', '')
        hx = ''.join(l.strip() for l in s.split('\n')
                     if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
        b = bytes.fromhex(hx) if hx else b''
        if not b:
            log("!! empty read at 0x%x" % (addr + len(out)))
            break
        out += b
    return out

def dump(label, addr, n, b):
    log("=== %s @ 0x%08x (%d bytes, got %d) ===" % (label, addr, n, len(b)))
    for o in range(0, len(b), 16):
        seg = b[o:o+16]
        log("  %08x  %-47s  %s" % (addr + o, seg.hex(' '),
            ''.join(chr(c) if 32 <= c < 127 else '.' for c in seg)))

t = login(HOST, 'admin', 'admin')
try:
    targets = [
        ("gs_ztebootinfo", 0x40696DDC, 1364),
        ("bootPara",       0x4069613C, 1364),
        ("pdt_verinfo",    0x4069685C, 1348),
        ("gs_versioninfo", 0x40697330, 256),
        ("back_versioninfo", 0x40696748, 256),
    ]
    for label, addr, n in targets:
        b = read_mem(t, addr, n)
        dump(label, addr, n, b)
        if b:
            open(os.path.join(OUT, "ram_%s.bin" % label), "wb").write(b)
            log("saved ram_%s.bin (%d)" % (label, len(b)))
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print("WROTE", LOG)
