#!/bin/sh
# Cho phep SSID UTF-8: bind-mount common_lib.js da bo sung validator ASCII.
LOG=/usercfg/boot.log
log(){ echo "$(date) [utf8ssid] $*" >> "$LOG"; }
F=/usercfg/features/40_utf8ssid
SRC=$F/common_lib.js
MNT=/home/httpd/public/jquery/common_lib.js

if [ ! -f "$SRC" ]; then log "ERR: $SRC missing"; exit 1; fi
umount "$MNT" 2>/dev/null
if mount -o bind "$SRC" "$MNT"; then
    log "bind mount OK"
else
    log "ERR: bind mount fail"
    exit 1
fi
exit 0
