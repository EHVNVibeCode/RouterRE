#!/bin/sh
# Xem trạng thái repeater: sh /data/hook/modules/repeater/status.sh
. /data/hook/lib/common.sh
. /data/hook/modules/repeater/config.sh

case "$UPSTREAM_BAND" in
    5G|5g) IF=apclii0; DAT=/tmp/etc/Wireless/RT2860AP_AC/RT2860AP.dat ;;
    *)     IF=apcli0;  DAT=/tmp/etc/Wireless/RT2860AP/RT2860AP.dat ;;
esac

echo "=== repeater: ssid=$UPSTREAM_SSID band=$UPSTREAM_BAND if=$IF channel=$UPSTREAM_CHANNEL ==="
echo "--- config ---"
echo "REPEATER_ENABLED=$REPEATER_ENABLED AUTO_CONNECT=$AUTO_CONNECT AUTH=$AUTH_MODE ENC=$ENCRYP_TYPE"
echo "--- binds ---"
grep -E ' /usr/script/wlan_load.sh | /lib/modules/mt7615_ap.ko | /tmp/etc/Wireless/.*/RT2860AP.dat ' /proc/mounts 2>&1 || echo "(no binds)"
echo "--- driver ---"
grep '^mt7615_ap ' /proc/modules 2>&1 || echo "(mt7615_ap not loaded)"
echo "--- runtime .dat ---"
grep -E '^(Channel|AutoChannelSelect|ApCli(Enable|Ssid|Bssid|AuthMode|EncrypType|WPAPSK))=' "$DAT" 2>&1 || echo "(no .dat)"
echo "--- worker ---"
if [ -f /data/hook/modules/repeater/worker.pid ]; then
    echo "pid=$(cat /data/hook/modules/repeater/worker.pid 2>/dev/null)"
else
    echo "(no pid file)"
fi
echo "--- association ---"
iwconfig "$IF" 2>&1 | grep -v Warning | grep -E 'ESSID|Access Point|Mode|Frequency|Bit Rate|Link Quality' || true
echo "--- upstream IP/route ---"
ifconfig "$IF" 2>&1 | grep -E 'HWaddr|inet addr|RX packets|TX packets' || true
route -n 2>&1 | head -10
echo "--- NAT ---"
iptables -t nat -L POSTROUTING -n 2>&1 | grep -i "$IF" || echo "(no NAT rule)"
echo "--- local LAN (phải còn nguyên) ---"
brctl show br0 2>&1
echo "--- log (40 dòng cuối) ---"
tail -40 "$LOG_FILE" 2>&1
