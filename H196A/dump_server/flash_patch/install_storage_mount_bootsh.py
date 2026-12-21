#!/usr/bin/env python3
"""Add the mtd9 (storage) JFFS2 mount to /defcfg/boot.sh atomically."""
import os
import sys

HERE = r'Z:\VMShare\Router\H196A\dump_server'
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from tnclient import login

ORIGINAL = """#!/bin/sh
# Boot hook (da cai lai sau khi tro ve bank A).
# Khong chua cloudflared; de san cho muc dich khac.
echo boot_hook_active > /defcfg/boot.log
"""

NEW = """#!/bin/sh
# Boot hook (da cai lai sau khi tro ve bank A).
# Khong chua cloudflared; de san cho muc dich khac.
echo boot_hook_active > /defcfg/boot.log

# Mount the 79 MB "storage" partition (mtd9) as JFFS2 at /mnt/storage.
mkdir -p /mnt/storage
if mount -t jffs2 /dev/mtdblock9 /mnt/storage 2>>/defcfg/boot.log; then
    echo storage_mounted >> /defcfg/boot.log
else
    echo storage_mount_failed >> /defcfg/boot.log
fi
"""

# keep a local copy of the original
open(os.path.join(HERE, 'boot.sh.orig'), 'w', encoding='utf-8', newline='\n').write(ORIGINAL)

t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=60):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


# 0. confirm the live file still matches what we expect
r = cw('cat /defcfg/boot.sh', 'S0')
live = r.decode('latin1', 'replace').replace('\r', '')
print('LIVE BEFORE:\n' + live.split('; echo ')[0], flush=True)

# 1. write temp file via quoted heredoc, then syntax-check before replacing
payload = "cat > /defcfg/boot.sh.new <<'H196A_BOOT_EOF'\n" + NEW + "H196A_BOOT_EOF\n"
t.send(payload)
t.send('echo __OK_$(echo W1)\n')
r = t.read_until(['__OK_W1'], idle=0.5, total=60)
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-200:], flush=True)

r = cw('chmod 755 /defcfg/boot.sh.new; ls -l /defcfg/boot.sh.new; '
       'sh -n /defcfg/boot.sh.new; echo SYNTAX_RC=$?; cat /defcfg/boot.sh.new', 'W2')
print('TEMP CHECK:\n' + r.decode('latin1', 'replace').replace('\r', '')[:1200], flush=True)

# 2. atomic replace only after the temp file is good
r = cw('mv -f /defcfg/boot.sh.new /defcfg/boot.sh; ls -l /defcfg/boot.sh; '
       'echo __FINAL__; cat /defcfg/boot.sh', 'W3')
txt = r.decode('latin1', 'replace').replace('\r', '')
print('FINAL:\n' + txt.split('__FINAL__')[-1].split('; echo ')[0], flush=True)

t.close()
