#!/bin/sh
# udhcpc script for br0.
# The fiber PON is dead, so the ONT gets its network from a LAN cable plugged
# into another router. We KEEP the static 192.168.111.1 on br0 (so telnet stays
# reachable) and add the DHCP lease as an extra address, plus default route/DNS.
LOG=/data/lan_client.log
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
        if ! /sbin/ip addr show dev "$interface" 2>/dev/null | grep -q "inet $ip/"; then
            /sbin/ip addr add "$ip/$P" dev "$interface" >>"$LOG" 2>&1
        fi
        if [ -n "$router" ]; then
            /sbin/ip route replace default via "$router" dev "$interface" >>"$LOG" 2>&1
        fi
        if [ -n "$dns" ]; then
            : > /etc/resolv.conf
            for d in $dns; do
                echo "nameserver $d" >> /etc/resolv.conf
            done
        else
            echo "nameserver 8.8.8.8" > /etc/resolv.conf
        fi
        echo "$(date) [$1] ip=$ip/$P gw=$router dns=$dns" >> "$LOG"
        ;;
    deconfig|release|nak|leasefail|timeout)
        echo "$(date) [$1] iface=$interface" >> "$LOG"
        ;;
esac
exit 0
