#!/bin/sh
# Script tối giản cho udhcpc trên apcli0/apclii0.
# Chỉ cấu hình IP + default route + DNS, không đụng tcapi/WAN của Viettel.
[ -z "$1" ] && exit 1

case "$1" in
    deconfig)
        /sbin/ifconfig "$interface" 0.0.0.0 2>/dev/null
        ;;
    bound|renew)
        if [ -n "$broadcast" ] && [ -n "$subnet" ]; then
            /sbin/ifconfig "$interface" "$ip" netmask "$subnet" broadcast "$broadcast"
        elif [ -n "$subnet" ]; then
            /sbin/ifconfig "$interface" "$ip" netmask "$subnet"
        else
            /sbin/ifconfig "$interface" "$ip"
        fi
        if [ -n "$router" ]; then
            # Xóa default route cũ trên đúng interface này rồi thêm gateway mới.
            while /sbin/route del default dev "$interface" 2>/dev/null; do
                :
            done
            for r in $router; do
                /sbin/route add default gw "$r" dev "$interface" 2>/dev/null && break
            done
        fi
        if [ -n "$dns" ]; then
            : > /etc/resolv.conf
            for d in $dns; do
                echo "nameserver $d" >> /etc/resolv.conf
            done
        fi
        echo "[repeater-dhcp] $interface ip=$ip gw=$router dns=$dns" >> /data/boot.log
        ;;
esac
exit 0
