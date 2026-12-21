import sys, os, re, time, gzip, hashlib
sys.path.insert(0, r'C:\Users\EHVN\AppData\Local\Temp\opencode')
from tnclient import login

HOST, USER, PW = '192.168.22.253', 'admin', 'admin'
OUT = r'Z:\VMShare\Router\router_live'
CHUNK = 262144

def run_m(t, cmd, total=600):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

def parse_hex(rb):
    txt = rb.decode('latin1', 'replace')
    i = txt.rfind('__MK__')
    if i < 0:
        raise RuntimeError('marker not found (len=%d)' % len(txt))
    before = txt[:i]
    line = before.rsplit('\n', 1)[-1].replace('\r', '').strip()
    if not re.fullmatch(r'[0-9a-fA-F]*', line or '0'):
        m = re.search(r'([0-9a-fA-F]{32,})$', before.replace('\r', '').strip())
        line = m.group(1) if m else ''
    return bytes.fromhex(line) if line else b''

def query_size(t, remote):
    r = run_m(t, 'wc -c < %s' % remote)
    txt = r.decode('latin1', 'replace')
    nums = [int(x) for x in re.findall(r'\b(\d{1,12})\b', txt)]
    return nums[-1] if nums else -1

def pull_stream(t, remote, local, size, chunk=CHUNK, label=None):
    data = bytearray(); off = 0; t0 = time.time()
    while off < size:
        n = min(chunk, size - off)
        ok = False; last = None
        for attempt in range(5):
            try:
                r = run_m(t, "hexdump -s %d -n %d -v -e '1/1 \"%%02x\"' %s" % (off, n, remote))
                b = parse_hex(r)
                if len(b) == n:
                    ok = True; break
                last = 'got %d want %d' % (len(b), n)
            except Exception as e:
                last = str(e)
            time.sleep(0.3)
        if not ok:
            raise RuntimeError('chunk fail %s off=%d: %s' % (remote, off, last))
        data += b; off += n
        print('  %-24s %8d/%8d  %.0f KB/s' % (label or remote, off, size, (off/1024)/max(.001, time.time()-t0)), flush=True)
    os.makedirs(os.path.dirname(local), exist_ok=True)
    with open(local, 'wb') as f:
        f.write(data)
    return bytes(data)

print('connect...', flush=True)
t = login(HOST, USER, PW)
print(run_m(t, 'killall gzip; rm -f /tmp/pull_*.gz /var/pull_*.gz /var/p8.gz; sync; df -k', total=120).decode('latin1','replace'))

TODO = [(8,'rootfs',0x1040000),(9,'cuInformbin',0x500000),(10,'cuInformconf',0x100000),(11,'other',0x200000)]
for idx, name, exp in TODO:
    print('== mtd%d %s ==' % (idx, name), flush=True)
    rgz = '/var/pull_%d.gz' % idx
    rr = run_m(t, 'gzip -c /dev/mtdblock%d > %s; wc -c < %s' % (idx, rgz, rgz), total=1200)
    txt = rr.decode('latin1','replace')
    nums = [int(x) for x in re.findall(r'\b(\d{1,12})\b', txt)]
    gzsize = nums[-1] if nums else -1
    print('  gzsize', gzsize, flush=True)
    if gzsize <= 0 or gzsize > 33_000_000:
        print('  gzip failed -> raw device pull', flush=True)
        local_bin = os.path.join(OUT, 'mtd%d_%s.bin' % (idx, name))
        raw = pull_stream(t, '/dev/mtdblock%d' % idx, local_bin, exp, label='raw mtd%d' % idx)
    else:
        local_gz = os.path.join(OUT, 'mtd%d_%s.gz' % (idx, name))
        gz = pull_stream(t, rgz, local_gz, gzsize, label='mtd%d_%s.gz' % (idx, name))
        try:
            raw = gzip.decompress(gz)
        except Exception as e:
            print('  gunzip error', e, flush=True)
            raw = b''
        local_bin = os.path.join(OUT, 'mtd%d_%s.bin' % (idx, name))
        with open(local_bin, 'wb') as f:
            f.write(raw)
        run_m(t, 'rm -f %s' % rgz)
    print('  raw %d / exp %d  magic %s' % (len(raw), exp, raw[:4].hex()), flush=True)

# text files
TEXT_FILES = [
    '/etc/rc', '/etc/init.norm', '/etc/init.debug', '/etc/inittab', '/etc/fstab',
    '/etc/passwd', '/etc/shadow', '/etc/group', '/etc/hosts', '/etc/services',
    '/etc/inetd.conf', '/etc/version', '/etc/oneFirmwareVersion', '/etc/origin_rc_pax',
    '/etc/rdpa_dm_init.sh', '/etc/db_default_auto_cfg.xml',
    '/var/hostapd-phy0.conf', '/var/hostapd-phy1.conf', '/var/sta-phy1.conf',
    '/tmp/PSD.bin', '/tmp/cal_wlan0.bin',
]
print('== text files ==', flush=True)
for rf in TEXT_FILES:
    try:
        size = query_size(t, rf)
        if size < 0 or size > 2_000_000:
            print('  skip', rf, size, flush=True); continue
        b = pull_stream(t, rf, os.path.join(OUT, 'files', rf.lstrip('/').replace('/', os.sep)), size, label=rf)
        print('  %-32s %d' % (rf, len(b)), flush=True)
    except Exception as e:
        print('  skip', rf, e, flush=True)

print('== listings ==', flush=True)
listings = {
    'listing_find_rootfs.txt': 'find / -xdev | sort',
    'listing_ls_keydirs.txt': 'ls -laR /etc /config_files /CuInform /usercfg /defcfg /wlan /home /kmodule 2>/dev/null',
    'proc_all.txt': 'cat /proc/mtd; echo; cat /proc/cmdline; echo; cat /proc/mounts; echo; cat /proc/partitions; echo; cat /proc/version; echo; cat /proc/filesystems; echo; cat /proc/devices; echo; lsmod',
}
for fn, cmd in listings.items():
    r = run_m(t, cmd, total=300)
    with open(os.path.join(OUT, fn), 'wb') as f:
        f.write(r)
    print('  %s %d bytes' % (fn, len(r)), flush=True)

print('== /proc/config.gz ==', flush=True)
r = run_m(t, 'test -f /proc/config.gz && echo YES || echo NO')
if b'YES' in r:
    s = query_size(t, '/proc/config.gz')
    if s > 0:
        pull_stream(t, '/proc/config.gz', os.path.join(OUT, 'proc_config.gz'), s, label='proc_config.gz')
else:
    print('  not present', flush=True)

# manifest by scanning local files
print('== manifest ==', flush=True)
NAMES = {1:'Bootloader',2:'tag',3:'wifi',4:'usercfg',5:'defcfg',6:'kernel1',7:'kernel2',8:'rootfs',9:'cuInformbin',10:'cuInformconf',11:'other'}
EXP = {1:0x100000,2:0x100000,3:0x100000,4:0x200000,5:0x200000,6:0x360000,7:0x360000,8:0x1040000,9:0x500000,10:0x100000,11:0x200000}
with open(os.path.join(OUT, 'manifest.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('idx\tname\texpected\trawsize\tmagic\tsha256\tstatus\n')
    for idx in range(1,12):
        p = os.path.join(OUT, 'mtd%d_%s.bin' % (idx, NAMES[idx]))
        if not os.path.exists(p):
            f.write('%d\t%s\t%d\t-\t-\t-\tMISSING\n' % (idx, NAMES[idx], EXP[idx])); continue
        d = open(p,'rb').read()
        st = 'OK' if len(d)==EXP[idx] else 'SIZE_MISMATCH'
        f.write('%d\t%s\t%d\t%d\t%s\t%s\t%s\n' % (idx, NAMES[idx], EXP[idx], len(d), d[:4].hex(), hashlib.sha256(d).hexdigest(), st))
t.close()
print('DONE', flush=True)
