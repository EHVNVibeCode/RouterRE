#!/bin/sh
# 50_wlansync - mac dinh TAT "Wireless Configuration Sync" moi lan vao repeater.
#
# Khong luu / khoi phuc lua chon nua (bo sync.conf).
# cspd -> MultiapRepeaterConfig() -> MultiapSTAIFSyncEnableWorkMode(7)
# ep STAIF.SyncEnable = 1 moi lan vao che do repeater (luc boot / doi che do).
# apply.sh ep ve 0 luc vao repeater va trong GRACE giay sau do (de phong
# cspd ghi de tre). Sau GRACE khong can thiep: nguoi dung co the bat tam thoi
# trong web UI de copy cau hinh mot lan; lan sau vao repeater lai mac dinh tat.
#
# Ten mang upstream van duoc luu trong DB cau hinh, nen khong can bat sync
# de giu ten mang (dung nhu yeu cau).
#
# Chay tu 60_repeater_bridge/watchdog.sh moi 20s (chi khi dang repeater).
LOG=/usercfg/boot.log
log(){ echo "$(date) [wlansync] $*" >> "$LOG"; }

SEEN=/var/tmp/wlansync.seen      # da ap dung mac dinh tat lan truoc
LASTMODE=/var/tmp/wlansync.mode  # che do lan truoc
ENTRYTS=/var/tmp/wlansync.ts     # thoi diem vao repeater
GUARD=/var/tmp/wlansync.guard    # dang cho lan ghi de cua cspd
GRACE=300                        # giay toi da cho cspd ghi de

. /usercfg/features/60_repeater_bridge/mode.sh 2>/dev/null
MODE=$(repeater_current_mode 2>/dev/null)
PREV=$(cat "$LASTMODE" 2>/dev/null)
echo "$MODE" > "$LASTMODE"
[ "$MODE" = "repeater" ] || exit 0

CUR=$(sendcmd 1 DB p STAIF 2>/dev/null | \
      sed -n 's/.*name="SyncEnable" val="\([^"]*\)".*/\1/p' | sed -n 1p)
case "$CUR" in
    0|1) ;;
    *) log "khong doc duoc STAIF.SyncEnable -> bo qua"; exit 0 ;;
esac

force_off(){
    log "SyncEnable $CUR -> 0 (mac dinh tat)"
    sendcmd 1 DB set STAIF 0 SyncEnable 0 >/dev/null 2>&1
    sendcmd 1 DB save >/dev/null 2>&1
    sendcmd 1 wlan_mgr apcli 0 >/dev/null 2>&1
    echo 0 > "$SEEN"
}

# --- vua vao repeater (boot / doi che do) ----------------------------------
if [ "$PREV" != "repeater" ] || [ ! -f "$SEEN" ] || [ ! -f "$ENTRYTS" ]; then
    if [ "$CUR" != "0" ]; then
        force_off
        touch "$GUARD"          # cspd co the con ep tre 1 lan nua
    else
        log "vao repeater, SyncEnable da la 0"
    fi
    echo 0 > "$SEEN"
    date +%s > "$ENTRYTS"
    exit 0
fi

# --- dang o repeater: chi chong cspd ep tre trong GRACE --------------------
if [ -f "$GUARD" ]; then
    NOW=$(date +%s); TS=$(cat "$ENTRYTS" 2>/dev/null)
    if [ -n "$TS" ] && [ $((NOW - TS)) -gt $GRACE ]; then
        rm -f "$GUARD"
        log "het GRACE, thoi can thiep (mac dinh tat da ap dung)"
    elif [ "$CUR" != "0" ]; then
        log "cspd ghi de tre SyncEnable=$CUR -> 0"
        force_off
        exit 0
    else
        rm -f "$GUARD"
    fi
fi

# Khong ghi lai lua chon nguoi dung vao /usercfg/sync.conf nua.
exit 0
