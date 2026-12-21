import sys
sys.path.insert(0, r'Z:\VMShare\Router\analysis\tools')
from tnclient import login
HOST='192.168.22.253'
def run(t,c,total=60):
    t.send(c+"; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.6, total=total)
def txt(rb):
    s=rb.decode('latin1','replace'); i=s.rfind('__MK__'); return s[:i] if i>=0 else s
t=login(HOST,'admin','admin')
try:
    for c in ["busybox --list | grep -E 'cksum|md5|sha1|sha256|crc32|sum'",
              "which cksum md5sum sha1sum sha256sum crc32 sum 2>&1",
              "cd /tmp && echo -n abc > t.txt && (cksum t.txt; md5sum t.txt; sha1sum t.txt) 2>&1",
              "df -h /tmp /usercfg | sed -n '1,6p'"]:
        print("=== "+c); print(txt(run(t,c,90)))
finally:
    t.close()
