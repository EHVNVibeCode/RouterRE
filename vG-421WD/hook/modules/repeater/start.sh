#!/bin/sh
# Module: repeater
# Chạy sớm từ /data/hook/boot.sh (trước khi wlan service gọi wlan_load.sh).
# Nhiệm vụ ở đây chỉ là bind driver đã vá và wrapper wlan_load.sh.
# Việc cấu hình/kết nối apcli nằm trong worker.sh (chạy nền).
# KHÔNG bridge apcli0 vào br0: giữ chế độ routed/NAT, tránh loop L2/DHCP.
. /data/hook/lib/common.sh
. /data/hook/modules/repeater/config.sh

[ "$REPEATER_ENABLED" = "1" ] || { log "[repeater] disabled"; exit 0; }

DIR=/data/hook/modules/repeater
WRAP=$DIR/wlan_load_wrapper.sh
ORIG=$DIR/wlan_load_orig.sh
DRV=$DIR/mt7615_ap_patched.ko
WRAP_TARGET=/usr/script/wlan_load.sh
DRV_TARGET=/lib/modules/mt7615_ap.ko

is_mounted() {
    grep -F " $1 " /proc/mounts >/dev/null 2>&1
}

case "$UPSTREAM_BAND" in
    5G|5g) IF=apclii0 ;;
    *)     IF=apcli0 ;;
esac

log "[repeater] early hook: band=$UPSTREAM_BAND if=$IF ssid=$UPSTREAM_SSID channel=$UPSTREAM_CHANNEL auto=$AUTO_CONNECT"

# 1) Bind wrapper lên wlan_load.sh để kịp vá .dat trước khi insmod driver.
if [ -f "$WRAP" ] && [ -f "$WRAP_TARGET" ]; then
    chmod 755 "$WRAP" "$ORIG" 2>/dev/null
    if is_mounted "$WRAP_TARGET"; then
        log "[repeater] wrapper already bound: $WRAP_TARGET"
    elif mount -o bind "$WRAP" "$WRAP_TARGET" >>"$LOG_FILE" 2>&1; then
        log "[repeater] bound wrapper -> $WRAP_TARGET"
    else
        log "[repeater] WARN: bind wrapper FAILED"
    fi
else
    log "[repeater] WARN: missing wrapper/original ($WRAP / $ORIG)"
fi

# 2) Bind driver đã vá lên /lib/modules/mt7615_ap.ko trước khi wlan_load insmod.
if [ -f "$DRV" ]; then
    chmod 644 "$DRV" 2>/dev/null
    if is_mounted "$DRV_TARGET"; then
        log "[repeater] driver already bound: $DRV_TARGET"
    elif mount -o bind "$DRV" "$DRV_TARGET" >>"$LOG_FILE" 2>&1; then
        log "[repeater] bound patched driver -> $DRV_TARGET ($(wc -c < "$DRV") bytes)"
    else
        log "[repeater] WARN: bind patched driver FAILED"
    fi
else
    log "[repeater] WARN: missing patched driver $DRV"
fi

# 3) Worker nền: chờ driver/wlan_load xong rồi mới cấu hình apcli.
if [ "$AUTO_CONNECT" = "1" ]; then
    if [ -f "$DIR/worker.pid" ]; then
        _pid=$(cat "$DIR/worker.pid" 2>/dev/null)
        if [ -n "$_pid" ] && kill -0 "$_pid" 2>/dev/null; then
            log "[repeater] worker already running pid=$_pid"
            exit 0
        fi
        rm -f "$DIR/worker.pid"
    fi
    /bin/sh "$DIR/worker.sh" >>"$LOG_FILE" 2>&1 &
    echo $! > "$DIR/worker.pid"
    log "[repeater] worker started pid=$!"
else
    log "[repeater] AUTO_CONNECT=0: driver/.dat prepared only, no association"
fi

exit 0
