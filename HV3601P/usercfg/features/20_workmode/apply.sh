#!/bin/sh
# Khoi phuc trang Work Mode (mpworkmode): bind-mount globalenv_register da patch.
LOG=/usercfg/boot.log
log(){ echo "$(date) [workmode] $*" >> "$LOG"; }
F=/usercfg/features/20_workmode
SRC=$F/globalenv_register_patched.lua
DST=/var/lua_session/globalenv_register.lua
MNT=/home/httpd/webmodules/config/globalenv_register.lua

if [ ! -f "$SRC" ]; then log "ERR: $SRC missing"; exit 1; fi
mkdir -p /var/lua_session
cp "$SRC" "$DST"
chmod 755 "$DST"
umount "$MNT" 2>/dev/null
if mount -o bind "$DST" "$MNT"; then
    log "bind mount OK"
else
    log "ERR: bind mount fail"
    exit 1
fi
exit 0
