import sys, os
sys.path.insert(0, r'C:\Users\EHVN\AppData\Local\Temp\opencode')
from tnclient import login

OUT = r'Z:\VMShare\Router\router_live'
def run_m(t, cmd, total=300):
    t.send(cmd + "; echo __M''K__\n")
    return t.read_until([b'__MK__'], idle=0.5, total=total)

t = login('192.168.22.253', 'admin', 'admin')
r1 = run_m(t, 'find /etc /bin /sbin /usr /lib /kmodule /home /config_files /CuInform /usercfg /defcfg /wlan 2>/dev/null')
r2 = run_m(t, 'ls -laR /bin /sbin /usr /lib /kmodule /home /config_files 2>/dev/null')
t.close()

def clean(rb):
    txt = rb.decode('latin1', 'replace')
    i = txt.rfind('__MK__')
    if i >= 0:
        txt = txt[:i]
    # drop echoed command: first line(s) up to and including the echo
    # the echo ends with the marker text; remove everything up to the last CRLF before data
    # safer: remove the first line
    lines = txt.split('\n')
    if lines:
        lines = lines[1:]
    return '\n'.join(lines)

f1 = clean(r1)
# sort locally
lines = sorted(set(l for l in f1.splitlines() if l.strip()))
with open(os.path.join(OUT, 'listing_find.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines) + '\n')
open(os.path.join(OUT, 'listing_find_raw.txt'), 'w', encoding='utf-8', newline='\n').write(f1)
f2 = clean(r2)
with open(os.path.join(OUT, 'listing_ls_binlib.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f2)
print('find lines', len(lines), 'ls bytes', len(f2))
