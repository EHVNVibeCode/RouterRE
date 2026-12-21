#!/bin/sh
# Worker chạy nền sau khi driver mt7615_ap đã được nạp bởi wlan_load.sh.
# Chỉ làm việc khi AUTO_CONNECT=1 trong config.sh.
. /data/hook/lib/common.sh
. /data/hook/modules/repeater/config.sh

DIR=/data/hook/modules/repeater

case "$UPSTREAM_BAND" in
    5G|5g) IF=apclii0 ;;
    *)     IF=apcli0 ;;
esac

log "[worker] waiting for $IF and wlan_load finish (band=$UPSTREAM_BAND)"

# Interface chỉ xuất hiện sau khi driver/wlan_load đã nạp xong.
# Không dùng /tmp/wlan_init_protection làm điều kiện: vendor script có khi
# để lại giá trị 1 làm worker đợi đến timeout mà không bao giờ cấu hình.
repeater_ready() {
    ifconfig "$IF" >/dev/null 2>&1 || return 1
    lsmod 2>/dev/null | grep -q mt7615_ap || return 1
    return 0
}

if ! wait_for "$WAIT_DRIVER" repeater_ready; then
    log "[worker] timeout waiting for $IF/wlan_load after ${WAIT_DRIVER}s"
    rm -f "$DIR/worker.pid"
    exit 1
fi

log "[worker] ready: $IF present; configuring AP-Client from config.sh"
log "[worker] ssid=$UPSTREAM_SSID auth=$AUTH_MODE enc=$ENCRYP_TYPE channel=$UPSTREAM_CHANNEL bssid=${UPSTREAM_BSSID:-<auto>}"
# Đợi vendor wlan service dọn dẹp xong; join quá sớm dễ bị Assoc Req Timeout.
sleep 20

iwpriv "$IF" set ApCliAutoConnect=0 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
iwpriv "$IF" set ApCliEnable=0 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
sleep 1
iwpriv "$IF" set ApCliAuthMode="$AUTH_MODE" 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
iwpriv "$IF" set ApCliEncrypType="$ENCRYP_TYPE" 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
iwpriv "$IF" set ApCliWPAPSK="$UPSTREAM_PASS" 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
if [ -n "$UPSTREAM_BSSID" ]; then
    iwpriv "$IF" set ApCliBssid="$UPSTREAM_BSSID" 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
fi
iwpriv "$IF" set ApCliSsid="$UPSTREAM_SSID" 2>&1 | while IFS= read -r l; do log "[worker] $l"; done

ifconfig "$IF" up 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
sleep 1
iwpriv "$IF" set ApCliEnable=1 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
sleep 1
# Lệnh này kích hoạt scan + tự join AP khớp SSID (ApCliAutoConnectExec).
iwpriv "$IF" set ApCliAutoConnect=1 2>&1 | while IFS= read -r l; do log "[worker] $l"; done
log "[worker] $IF enabled, auto-connect requested"

AP=""
i=0
while [ $i -lt $PAIR_WAIT ]; do
    # Chi chap nhan dia chi MAC that; "Not-Associated" se khong khop vi co dau '-'.
    AP=$(iwconfig "$IF" 2>/dev/null | sed -n 's/.*Access Point:[[:space:]]*\([0-9A-Fa-f:][0-9A-Fa-f:]*\).*/\1/p' | head -1)
    if [ -n "$AP" ] && [ "$AP" != "00:00:00:00:00:00" ]; then
        break
    fi
    AP=""
    sleep 1
    i=$((i + 1))
done

if [ -z "$AP" ]; then
    log "[worker] NOT associated after ${PAIR_WAIT}s"
    # Khong goi get_site_survey o day: lenh nay co the lam roi lien ket.
    rm -f "$DIR/worker.pid"
    exit 1
fi

log "[worker] ASSOCIATED ap=$AP"
iwconfig "$IF" 2>&1 | grep -v Warning | while IFS= read -r l; do log "[worker] $l"; done

# Routed/NAT: apcli lấy IP từ AP nguồn; LAN vẫn do br0/DHCP nội bộ phục vụ.
echo 1 > /proc/sys/net/ipv4/ip_forward 2>/dev/null
/sbin/udhcpc -i "$IF" -b -s "$DIR/udhcpc_repeater.sh" >>"$LOG_FILE" 2>&1

if iptables -t nat -C POSTROUTING -o "$IF" -j MASQUERADE 2>/dev/null; then
    log "[worker] NAT MASQUERADE already present for $IF"
else
    iptables -t nat -A POSTROUTING -o "$IF" -j MASQUERADE >>"$LOG_FILE" 2>&1 && \
        log "[worker] NAT MASQUERADE added for $IF" || \
        log "[worker] ERROR: add MASQUERADE failed"
fi

IP=""
i=0
while [ $i -lt $DHCP_WAIT ]; do
    IP=$(ifconfig "$IF" 2>/dev/null | sed -n 's/.*inet addr:\([0-9.]*\).*/\1/p' | head -1)
    if [ -n "$IP" ] && [ "$IP" != "0.0.0.0" ]; then
        break
    fi
    IP=""
    sleep 1
    i=$((i + 1))
done

if [ -n "$IP" ]; then
    log "[worker] DHCP OK: $IF ip=$IP"
else
    log "[worker] WARN: no DHCP IP on $IF after ${DHCP_WAIT}s (NAT rule still installed)"
fi

log "[worker] done (br0/DHCP local untouched)"
rm -f "$DIR/worker.pid"
exit 0
