#!/bin/sh
# udhcpc script: apply the lease to br0 (LAN bridge), not to the WAN iface
# that udhcpc happens to listen on. Keeps static 192.168.111.1 for telnet.
LOG=/data/lan_client.log
DEV=br0
[ -n "$1" ] || exit 0

case "$1" in
    bound|renew)
        [ -n "$ip" ] || exit 0
        case "$subnet" in
            255.255.255.0|"") P=24 ;;
            255.255.255.128) P=25 ;;
            255.255.255.192) P=26 ;;
            255.255.255.224) P=27 ;;
            255.255.255.240) P=28 ;;
            255.255.0.0)     P=16 ;;
            *)               P=24 ;;
        esac
        if ! /sbin/ip addr show dev "$DEV" 2>/dev/null | grep -q "inet $ip/"; then
            /sbin/ip addr add "$ip/$P" dev "$DEV" >>"$LOG" 2>&1
        fi
        if [ -n "$router" ]; then
            /sbin/ip route replace default via "$router" dev "$DEV" >>"$LOG" 2>&1
        fi
        if [ -n "$dns" ]; then
            : > /etc/resolv.conf
            for d in $dns; do
                echo "nameserver $d" >> /etc/resolv.conf
            done
        else
            echo "nameserver 8.8.8.8" > /etc/resolv.conf
        fi
        echo "$(date) [$1] iface=$interface ip=$ip/$P gw=$router dns=$dns" >> "$LOG"
        ;;
    deconfig|release|nak|leasefail|timeout)
        echo "$(date) [$1] iface=$interface" >> "$LOG"
        ;;
esac
exit 0
