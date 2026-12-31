#!/bin/sh
# 70_wisp/common.sh - dung chung cho apply.sh va watchdog.sh
# apcli0 (WiFi 2.4GHz) = WAN; br0 = LAN, DHCP server 192.168.2.x, NAT.

LOG=/usercfg/boot.log
wlog(){ echo "$(date) [wisp] $*" >> "$LOG"; }

WAN=apcli0
BR=br0
WANIP=192.168.1.200
GW=192.168.1.1
LANNET=192.168.2.0/24
LANIP=192.168.2.253
DNS1=192.168.1.1
DNS2=8.8.8.8
CONF=/usercfg/wisp.conf
[ -f "$CONF" ] && . "$CONF"

wisp_up(){
    ip link show "$WAN" 2>/dev/null | grep -q 'state UP' || return 1
    return 0
}

wisp_assoc(){
    iw dev "$WAN" link 2>/dev/null | grep -q '^Connected to' || return 1
    return 0
}

# dam bao apcli0 da ket noi (vendor khong tu lam dieu nay sau reboot)
wisp_ensure_assoc(){
    wisp_assoc && return 0
    wlog "apcli0 chua associate -> apcli on/apcli 0"
    sendcmd 1 wlan_mgr apcli on >/dev/null 2>&1
    sendcmd 1 wlan_mgr apcli 0 >/dev/null 2>&1
    n=0
    while [ $n -lt 20 ]; do
        wisp_assoc && return 0
        sleep 2; n=$((n+2))
    done
    return 1
}

# Chi goi luc boot: reset toan bo wifi neu van chua associate
wisp_ensure_assoc_full(){
    wisp_ensure_assoc && return 0
    wlog "van chua associate -> wlansetall"
    sendcmd 1 wlan_mgr wlansetall >/dev/null 2>&1
    n=0
    while [ $n -lt 40 ]; do
        wisp_assoc && return 0
        sleep 2; n=$((n+2))
    done
    return 1
}

wisp_net(){
    wisp_up || return 1

    # 1) apcli0 KHONG duoc nam trong br0 (no la WAN, khong bridge)
    if brctl show "$BR" 2>/dev/null | grep -qw "$WAN"; then
        brctl delif "$BR" "$WAN" 2>/dev/null && wlog "go $WAN khoi $BR"
    fi

    # 2) IP WAN tinh (khong co DHCP client tren firmware nay)
    if ! ip -4 addr show "$WAN" 2>/dev/null | grep -q "inet $WANIP/"; then
        ip addr flush dev "$WAN" 2>/dev/null
        ip addr add "$WANIP/24" dev "$WAN" 2>/dev/null
        ip link set "$WAN" up 2>/dev/null
        wlog "WAN=$WANIP/24"
    fi

    # 3) default route qua gateway upstream
    ip route replace default via "$GW" dev "$WAN" 2>/dev/null

    # 4) forward + NAT cho LAN -> WAN
    echo 1 > /proc/sys/net/ipv4/ip_forward 2>/dev/null
    iptables -C FORWARD -s "$LANNET" -j ACCEPT 2>/dev/null || \
        iptables -I FORWARD 1 -s "$LANNET" -j ACCEPT 2>/dev/null
    iptables -C FORWARD -d "$LANNET" -m state --state ESTABLISHED,RELATED -j ACCEPT 2>/dev/null || \
        iptables -I FORWARD 2 -d "$LANNET" -m state --state ESTABLISHED,RELATED -j ACCEPT 2>/dev/null
    iptables -t nat -C POSTROUTING -s "$LANNET" -o "$WAN" -j MASQUERADE 2>/dev/null || \
        iptables -t nat -I POSTROUTING 1 -s "$LANNET" -o "$WAN" -j MASQUERADE 2>/dev/null

    # 5) DNS: dnsmasq doc /var/tmp/default_resolv_proxy.conf
    printf 'nameserver %s\nnameserver %s\n' "$DNS1" "$DNS2" > /var/tmp/default_resolv_proxy.conf
    kill -HUP $(pgrep dnsmasq) 2>/dev/null

    # 6) DHCP server LAN phai BAT (vendor co the tat khi vao repeater)
    if [ "$(sendcmd 1 DB p DHCP4sServer 2>/dev/null | sed -n 's/.*name="Enable" val="\([^"]*\)".*/\1/p' | sed -n 1p)" != "1" ]; then
        sendcmd 1 DB set DHCP4sServer 0 Enable 1 >/dev/null 2>&1
        wlog "bat lai DHCP4sServer"
    fi
    if [ "$(sendcmd 1 DB p DHCP4sPool 2>/dev/null | sed -n 's/.*name="Enable" val="\([^"]*\)".*/\1/p' | sed -n 1p)" != "1" ]; then
        sendcmd 1 DB set DHCP4sPool 0 Enable 1 >/dev/null 2>&1
        sendcmd 1 DB set DHCP4sPool 0 Status 1 >/dev/null 2>&1
        wlog "bat lai DHCP4sPool"
    fi
    return 0
}
