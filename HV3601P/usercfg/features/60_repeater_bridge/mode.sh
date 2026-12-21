#!/bin/sh
# /usercfg/features/60_repeater_bridge/mode.sh
# Kiem tra che do lam viec hien tai va don dep khi KHONG phai repeater.
# Dung chung cho apply.sh, watchdog.sh va boot.sh.
#
# Cach xac dinh: WanMode.ShowWorkMode = so thu tu (0-based) cua row trong
# MultiapWorkMode. Neu row do co WorkMode="repeater" -> dang o che do repeater.
# Du phong: apcli0 khong ton tai (chip khong ho tro) -> khong phai repeater.

R_F=/usercfg/features/60_repeater_bridge
R_BR=br0
R_WAN=apcli0
R_MGMT_IP=192.168.22.253
R_MGMT_NET=192.168.22.0/24
R_CONF=/usercfg/repeater.conf
R_LOG=/usercfg/boot.log
R_DNSFILE=/var/tmp/repeater.dns

rlog(){ echo "$(date) [repeater] $*" >> "$R_LOG"; }

# in ra ten WorkMode dang bat (auto_dhcp, auto_ppp, repeater, router, ...)
repeater_current_mode(){
    row=$(sendcmd 1 DB p WanMode 2>/dev/null | \
          sed -n 's/.*name="ShowWorkMode" val="\([^"]*\)".*/\1/p' | sed -n 1p)
    [ -n "$row" ] || { echo ""; return; }
    # lay WorkMode cua row thu $row (0-based)
    sendcmd 1 DB p MultiapWorkMode 2>/dev/null | \
        awk -F'"' -v want="$row" '
            /<Row No=/ { r = $2 }
            /name="WorkMode" val=/ { if (r == want) { print $4; exit } }
        '
}

# 0 = dang repeater, 1 = khong phai
repeater_is_active(){
    ip link show $R_WAN >/dev/null 2>&1 || return 1
    m=$(repeater_current_mode)
    [ "$m" = "repeater" ]
}

# xoa co "da don dep" khi quay lai repeater
repeater_mark_active(){
    rm -f /var/tmp/repeater.cleaned
}

# Don toan bo thay doi cua tinh nang nay (goi khi thoat khoi che do repeater)
repeater_cleanup(){
    # chi don 1 lan cho moi lan chuyen che do (tranh chay lai moi 20s)
    [ -f /var/tmp/repeater.cleaned ] && return 0
    rlog "thoat che do repeater -> don dep"

    # KHONG dung watchdog: no phai song tiep de phat hien khi nguoi dung
    # bat lai repeater (khong can reboot). Watchdog tu bo qua khi khong repeater.

    # go apcli0 khoi br0 (tra ve cho vendor quan ly)
    if brctl show $R_BR 2>/dev/null | grep -qw $R_WAN; then
        brctl delif $R_BR $R_WAN 2>/dev/null && rlog "go $R_WAN khoi $R_BR"
    fi

    # xoa IP/route do tinh nang nay dat (chi cai cua minh, khong dung vendor)
    gw=$(sed -n 's/^GW=//p' $R_CONF 2>/dev/null | sed -n 1p)
    net=$(sed -n 's/^NET=//p' $R_CONF 2>/dev/null | sed -n 1p)
    ip=$(sed -n 's/^IP=//p' $R_CONF 2>/dev/null | sed -n 1p)
    if [ -n "$gw" ]; then
        [ "$(ip route 2>/dev/null | sed -n 's/^default via \([0-9.]*\) dev .*/\1/p' | sed -n 1p)" = "$gw" ] && \
            ip route del default 2>/dev/null && rlog "xoa default route qua $gw"
        for t in table.DEV.IP.IF1 table.csplan; do
            ip route del default via $gw dev $R_BR table $t 2>/dev/null
        done
    fi
    [ -n "$net" ] && {
        ip route del $net dev $R_BR 2>/dev/null
        for t in table.DEV.IP.IF1 table.csplan; do
            ip route del $net dev $R_BR table $t 2>/dev/null
        done
    }
    [ -n "$ip" ] && ip addr del $ip/24 dev $R_BR 2>/dev/null
    # truong hop da doi LAN sang 192.168.123.x (upstream trung 192.168.22.x)

    # xoa NAT/DNAT cua tinh nang
    iptables -t nat -S POSTROUTING 2>/dev/null | grep -- "-s $R_MGMT_NET -o $R_BR -j SNAT" | \
        sed -n 's/^-A \(.*\)$/\1/p' | while IFS= read -r r; do iptables -t nat -D $r 2>/dev/null; done
    iptables -t nat -S PREROUTING 2>/dev/null | grep -- "-s $R_MGMT_NET -i $R_BR -p" | \
        sed -n 's/^-A \(.*\)$/\1/p' | while IFS= read -r r; do iptables -t nat -D $r 2>/dev/null; done
    iptables -D FORWARD -s $R_MGMT_NET -j ACCEPT 2>/dev/null
    iptables -D FORWARD -d $R_MGMT_NET -m state --state ESTABLISHED,RELATED -j ACCEPT 2>/dev/null

    # bat lai arp_stolen (mac dinh cua HV3601P)
    [ -w /proc/net/bridge/arp_stolen ] && echo 3 > /proc/net/bridge/arp_stolen 2>/dev/null

    # tra DHCP server noi bo ve BAT (che do router can no)
    sendcmd 1 DB set DHCP4sServer 0 Enable 1 >/dev/null 2>&1
    sendcmd 1 DB set DHCP4sPool 0 Enable 1 >/dev/null 2>&1
    sendcmd 1 DB set DHCP4sPool 0 Status 1 >/dev/null 2>&1
    sendcmd 1 DB save >/dev/null 2>&1

    # tra IP LAN cho vendor (neu da bi doi sang 192.168.123.253 khi trung subnet)
    ip addr del 192.168.123.253/24 dev $R_BR 2>/dev/null
    cur_lan=$(sendcmd 1 DB p IPv4Address 2>/dev/null | sed -n 's/.*name="IPAddress" val="\([^"]*\)".*/\1/p' | sed -n 1p)
    if [ "$cur_lan" = "192.168.123.253" ]; then
        sendcmd 1 DB set IPv4Address 0 IPAddress 192.168.22.253 >/dev/null 2>&1
        sendcmd 1 DB set DHCP4sPool 0 MinAddress 192.168.22.1 >/dev/null 2>&1
        sendcmd 1 DB set DHCP4sPool 0 MaxAddress 192.168.22.252 >/dev/null 2>&1
        sendcmd 1 DB set DHCP4sPool 0 IPRouters 192.168.22.253 >/dev/null 2>&1
        sendcmd 1 DB set DHCP4sPool 0 SubnetMask 255.255.255.0 >/dev/null 2>&1
        rlog "tra LAN ve 192.168.22.253"
    fi
    ip addr add 192.168.22.253/24 dev $R_BR 2>/dev/null
    sendcmd 1 DB save >/dev/null 2>&1

    rm -f $R_CONF /var/tmp/repeater.ip $R_DNSFILE
    rm -f /var/tmp/repeater.lock
    touch /var/tmp/repeater.cleaned
    rlog "don dep xong"
}
