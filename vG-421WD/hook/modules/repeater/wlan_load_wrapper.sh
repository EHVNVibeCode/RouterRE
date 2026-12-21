#!/bin/sh
# Wrapper được bind lên /usr/script/wlan_load.sh.
# wlan_cc chỉ gọi script này SAU khi generator đã tạo xong .dat runtime
# (wlanBoot=1 && wlanBoot_ac=1), nên đây là thời điểm an toàn để:
#   1. copy .dat runtime
#   2. vá Channel + thêm các khóa ApCli* từ config.sh
#   3. bind bản đã vá đè lên .dat runtime
#   4. chạy script gốc (insmod driver đã được bind từ trước)
. /data/hook/lib/common.sh
. /data/hook/modules/repeater/config.sh

DIR=/data/hook/modules/repeater
ORIG=$DIR/wlan_load_orig.sh

case "$UPSTREAM_BAND" in
    5G|5g)
        DAT=/tmp/etc/Wireless/RT2860AP_AC/RT2860AP.dat
        WORK=/tmp/repeater_5g.dat
        ;;
    *)
        DAT=/tmp/etc/Wireless/RT2860AP/RT2860AP.dat
        WORK=/tmp/repeater_2g.dat
        ;;
esac

exec_orig() {
    if [ -f "$ORIG" ]; then
        exec /bin/sh "$ORIG"
    fi
    log "[wlan_wrap] ERROR: missing original script $ORIG"
    exit 1
}

[ "$REPEATER_ENABLED" = "1" ] || exec_orig

log "[wlan_wrap] start band=$UPSTREAM_BAND ssid=$UPSTREAM_SSID channel=$UPSTREAM_CHANNEL auto=$AUTO_CONNECT"

if [ ! -f "$DAT" ]; then
    log "[wlan_wrap] ERROR: runtime .dat missing: $DAT"
    exec_orig
fi

# Nếu đã bind rồi thì không lặp lại (tránh đệ quy khi script bị gọi 2 lần).
if grep -F " $DAT " /proc/mounts >/dev/null 2>&1; then
    log "[wlan_wrap] .dat already bound: $DAT"
    exec_orig
fi

# Chỉ nhận kênh dạng số; rỗng/không hợp lệ thì để 0 cho driver tự xử lý.
case "$UPSTREAM_CHANNEL" in
    ''|*[!0-9]*) CH=0 ;;
    *)           CH=$UPSTREAM_CHANNEL ;;
esac

if ! cp "$DAT" "$WORK"; then
    log "[wlan_wrap] ERROR: cannot copy $DAT -> $WORK"
    exec_orig
fi
chmod 644 "$WORK" 2>/dev/null

# Vá các khóa chung của radio 2.4G/5G. Xóa ApCli cũ (nếu có) rồi thêm lại
# từ config.sh; như vậy không phụ thuộc file .dat mẫu tĩnh.
# CH=0: gi? nguy?n auto-channel do generator t?o (de AP 5G len on ch kha dung).
# CH khac 0: ep kenh va tat auto-channel de tranh driver chon kenh khac.
if [ "$CH" = "0" ]; then
    sed -e "/^ApCli/d" "$DAT" > "$WORK" || {
        log "[wlan_wrap] ERROR: sed patch failed"
        exec_orig
    }
else
    sed -e "s/^Channel=.*/Channel=$CH/" \
        -e "s/^AutoChannelSelect=.*/AutoChannelSelect=0/" \
        -e "/^ApCli/d" \
        "$DAT" > "$WORK" || {
            log "[wlan_wrap] ERROR: sed patch failed"
            exec_orig
        }
fi

# 5G: doi ten AP phat lai (rai0) thanh SSID trong config.sh.
if [ -n "$REBROADCAST_SSID" ] && [ "$UPSTREAM_BAND" = "5G" ]; then
    sed -i "s/^SSID1=.*/SSID1=$REBROADCAST_SSID/" "$WORK" 2>/dev/null || \
        log "[wlan_wrap] WARN: cannot patch SSID1 in $WORK"
fi

# ApCliEnable=0 để driver KHÔNG tự join trong lúc init (tránh kẹt state machine).
{
    echo "ApCliEnable=0"
    echo "ApCliSsid=$UPSTREAM_SSID"
    echo "ApCliBssid=$UPSTREAM_BSSID"
    echo "ApCliAuthMode=$AUTH_MODE"
    echo "ApCliEncrypType=$ENCRYP_TYPE"
    echo "ApCliDefaultKeyID=$DEFAULT_KEY_ID"
    echo "ApCliWPAPSK=$UPSTREAM_PASS"
} >> "$WORK" || {
    log "[wlan_wrap] ERROR: append ApCli keys failed"
    exec_orig
}

if grep -q '^Channel=' "$WORK" 2>/dev/null; then
    :
else
    echo "Channel=$CH" >> "$WORK"
fi

if mount -o bind "$WORK" "$DAT" >>"$LOG_FILE" 2>&1; then
    log "[wlan_wrap] bound patched .dat -> $DAT (channel=$CH)"
else
    log "[wlan_wrap] WARN: bind patched .dat FAILED; using generated file"
fi

exec_orig
