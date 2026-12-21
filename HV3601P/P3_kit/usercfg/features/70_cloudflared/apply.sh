#!/bin/sh

# admin/@dminHV3601P
# /etc/resolv.conf la symlink -> /var/tmp/default_resolv.conf (tmpfs, trong luc boot).
# Go resolver cua cloudflared can nameserver that ; neu khong se fallback ::1:53.
printf 'nameserver %s\nnameserver %s\n' \
    "${CF_DNS1:-192.168.1.1}" "${CF_DNS2:-8.8.8.8}" > /var/tmp/default_resolv.conf
(
	# Chờ có mạng và set giờ (tối đa ~5 phút), thử lại mỗi 5 giây
    i=0
    while [ "$(date +%Y)" -lt 2026 ] && [ $i -lt 60 ]; do
        set -- $(curl -skI -m 5 https://www.google.com | grep -i '^date:' | tr -d '\r')
        case $4 in Jan)M=01;;Feb)M=02;;Mar)M=03;;Apr)M=04;;May)M=05;;Jun)M=06;;Jul)M=07;;Aug)M=08;;Sep)M=09;;Oct)M=10;;Nov)M=11;;Dec)M=12;;*)M=;; esac
        [ -n "$M" ] && date -u -s "$5-$M-$3 $6"
        i=$((i+1))
        [ "$(date +%Y)" -lt 2026 ] && sleep 5
    done
	cd /mnt/other
	export SSL_CERT_FILE=/usercfg/features/70_cloudflared/cacert.pem
	export TUNNEL_TOKEN=eyJhIjoiYTI2NjY5NWM4MDVjMzk3NzlmYmI2N2QzNzlhODhmOTAiLCJ0IjoiYTI3NmQ4NzctMjMyYi00NWJmLThmNzUtNWQ4N2Y2NzEyNDQ0IiwicyI6Ik5EZGpOMll6WkdNdFlqZGlNaTAwTXpneUxUaGhZV0V0T0dObU16VXdaV0ptWkRKaiJ9
	exec ./cloudflared.upx tunnel --no-autoupdate --protocol http2 --log-directory /var/tmp/cflog --loglevel warn run
) </dev/null >/dev/null 2>&1 &
exit 0
