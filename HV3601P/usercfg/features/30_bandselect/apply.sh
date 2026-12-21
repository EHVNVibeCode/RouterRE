#!/bin/sh
# Them khu vuc "Band selection" (Internet_Wlan_APChoose) vao trang Wireless Repeater.
LOG=/usercfg/boot.log
log(){ echo "$(date) [bandselect] $*" >> "$LOG"; }
F=/usercfg/features/30_bandselect
SRC=$F/multiap_work_mode_menu.lua
MNT=/home/httpd/webmodules/config/multiap_work_mode_menu.lua

if [ ! -f "$SRC" ]; then log "ERR: $SRC missing"; exit 1; fi
umount "$MNT" 2>/dev/null
if mount -o bind "$SRC" "$MNT"; then
    log "bind mount OK"
else
    log "ERR: bind mount fail"
    exit 1
fi
exit 0
