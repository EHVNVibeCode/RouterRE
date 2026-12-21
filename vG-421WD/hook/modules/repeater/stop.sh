#!/bin/sh
# Tắt repeater: hạ AP-Client, bỏ NAT, bỏ các bind mount (không đụng file gốc).
. /data/hook/lib/common.sh
. /data/hook/modules/repeater/config.sh

DIR=/data/hook/modules/repeater

case "$UPSTREAM_BAND" in
    5G|5g)
        IF=apclii0
        DAT=/tmp/etc/Wireless/RT2860AP_AC/RT2860AP.dat
        ;;
    *)
        IF=apcli0
        DAT=/tmp/etc/Wireless/RT2860AP/RT2860AP.dat
        ;;
esac

if [ -f "$DIR/worker.pid" ]; then
    _pid=$(cat "$DIR/worker.pid" 2>/dev/null)
    [ -n "$_pid" ] && kill "$_pid" 2>/dev/null
    rm -f "$DIR/worker.pid"
fi

ifconfig "$IF" down 2>/dev/null
iwpriv "$IF" set ApCliEnable=0 2>/dev/null
iptables -t nat -D POSTROUTING -o "$IF" -j MASQUERADE 2>/dev/null
umount "$DAT" 2>/dev/null
umount /usr/script/wlan_load.sh 2>/dev/null
umount /lib/modules/mt7615_ap.ko 2>/dev/null

log "[repeater] stopped: $IF down, NAT removed, binds removed (reboot reloads original driver)"
echo "repeater stopped"
