import sys, os, re, hashlib, time
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login

HOST = '192.168.22.253'
LOCAL = r'Z:\VMShare\Router\analysis\out\usercfg_boot.sh'
REMOTE = '/usercfg/boot.sh'
LOG = r'Z:\VMShare\Router\analysis\notes\prep_usercfg.txt'
buf = []


def log(s):
    print(s, flush=True)
    buf.append(s + '\n')


def run_m(t, cmd, total=120):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)


def txt(rb):
    s = rb.decode('latin1', 'replace')
    i = s.rfind('__MK__')
    return s[:i] if i >= 0 else s


def push(t, data, remote, chunk=400):
    pieces = [data[i:i + chunk] for i in range(0, len(data), chunk)]
    for i, p in enumerate(pieces):
        esc = ''.join('\\%03o' % b for b in p)
        redir = '>' if i == 0 else '>>'
        run_m(t, "printf '" + esc + "' " + redir + " " + remote)
    return len(pieces)


data = open(LOCAL, 'rb').read()
log('local boot.sh: %d bytes sha256=%s' % (len(data), hashlib.sha256(data).hexdigest()))

t = login(HOST, 'admin', 'admin')
try:
    log('\n== mount /usercfg ==')
    log(txt(run_m(t, "mount | grep -E 'usercfg|mtd4'; df | grep -E 'usercfg|mtd4'")))

    log('\n== current /usercfg ==')
    log(txt(run_m(t, "ls -la /usercfg")))

    # ghi thu de chac chan RW
    log('\n== write test ==')
    log(txt(run_m(t, "touch /usercfg/.wtest; echo TOUCH=$?; rm -f /usercfg/.wtest; echo RM=$?")))

    n = push(t, data, REMOTE)
    log('\n== pushed %d chunks to %s ==' % (n, REMOTE))
    log(txt(run_m(t, "ls -l %s; cat %s" % (REMOTE, REMOTE))))

    # xoa log cu de sau reboot de nhan biet lan chay moi
    log(txt(run_m(t, "rm -f /usercfg/boot.log; echo RM_LOG=$?; ls -l /usercfg/boot.log 2>&1")))

    # verify remote == local
    r = run_m(t, "hexdump -v -e '1/1 \"%%02x\"' %s" % REMOTE)
    s = txt(r).replace('\r', '')
    hx = ''.join(l.strip() for l in s.split('\n') if l.strip() and re.fullmatch(r'[0-9a-fA-F]+', l.strip()))
    rb = bytes.fromhex(hx) if hx else b''
    log('\nremote bytes=%d match_local=%s' % (len(rb), rb == data))
    if rb != data:
        log('MISMATCH! remote sha256=%s' % hashlib.sha256(rb).hexdigest())
finally:
    t.close()

open(LOG, 'w', encoding='utf-8', newline='\n').write(''.join(buf))
print('WROTE', LOG)
