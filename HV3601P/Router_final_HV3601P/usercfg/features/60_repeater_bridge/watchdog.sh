#!/bin/sh
# Watchdog 60_repeater_bridge: moi 20s kiem tra, mat gi thi goi lai apply.sh.
# Diem moi: upstream co the doi (router khac, subnet khac) ->
#   mat ARP gateway 2 lan lien tiep thi do lai toan bo (gateway + subnet + IP).
LOG=/usercfg/boot.log
log(){ echo "$(date) [repeater-wd] $*" >> "$LOG"; }
F=/usercfg/features/60_repeater_bridge
CONF=/usercfg/repeater.conf
WD_PID=/var/tmp/repeater.wd.pid
DNSFILE=/var/tmp/repeater.dns
BR=br0
WAN_IF=apcli0
MGMT_IP=192.168.22.253
MGMT_NET=192.168.22.0/24
TAB=$(printf '\t')
. $F/mode.sh
echo $$ > $WD_PID

# chi 1 watchdog duy nhat (so khop cmdline, tranh giet nham shell khac)
for p in $(pgrep -f 'watchdog.sh' 2>/dev/null); do
    [ "$p" = "$$" ] && continue
    cl=$(cat /proc/$p/cmdline 2>/dev/null | tr '\0' ' ')
    case "$cl" in
        *"$F/watchdog.sh"*) kill "$p" 2>/dev/null ;;
    esac
done

FAIL=0

while :; do
    sleep 20
    # che do khong phai repeater: don dep 1 lan roi chi ngoi cho,
    # nguoi dung bat lai repeater thi tu ap cau hinh (khong can reboot)
    if ! repeater_is_active; then
        ACTIVE=0
        repeater_cleanup
        continue
    fi
    ACTIVE=1
    ip link show $WAN_IF >/dev/null 2>&1 || continue
    ip link show $WAN_IF 2>/dev/null | grep -q 'state UP' || continue

    NEED=0
    REASON=""

    brctl show $BR 2>/dev/null | grep -qw $WAN_IF || { NEED=1; REASON="apcli0 khong trong br0"; }

    if [ "$(sendcmd 1 DB p DHCP4sServer 2>/dev/null | sed -n 's/.*name="Enable" val="\([^"]*\)".*/\1/p' | sed -n 1p)" != "0" ]; then
        NEED=1; REASON="DHCP server bi bat lai"
    fi

    ip -4 addr show $BR 2>/dev/null | grep -q "inet $MGMT_IP/" || { NEED=1; REASON="mat IP quan tri"; }

    GW=$(sed -n 's/^GW=//p' $CONF 2>/dev/null | sed -n 1p)
    NET=$(sed -n 's/^NET=//p' $CONF 2>/dev/null | sed -n 1p)
    IP=$(sed -n 's/^IP=//p' $CONF 2>/dev/null | sed -n 1p)

    if [ -z "$GW" ] || [ -z "$IP" ]; then
        NEED=1; REASON="chua co cau hinh upstream"
    else
        ip -4 addr show $BR 2>/dev/null | grep -q "inet $IP/" || { NEED=1; REASON="mat IP $IP"; }
        ip route 2>/dev/null | grep -q "^default via $GW dev $BR" || { NEED=1; REASON="mat default route"; }
        ip route show table table.DEV.IP.IF1 2>/dev/null | grep -q "^default via $GW dev $BR" || \
            { NEED=1; REASON="mat route policy"; }
    fi

    [ "$(cat /proc/net/bridge/arp_stolen 2>/dev/null | sed -n 1p)" = "0" ] || { NEED=1; REASON="arp_stolen != 0"; }

    # cspd ep STAIF.SyncEnable=1 moi lan vao repeater; 50_wlansync lo viec
    # khoi phuc lua chon va ghi nhan thay doi cua nguoi dung.
    /bin/sh /usercfg/features/50_wlansync/apply.sh 2>/dev/null

    if [ -n "$IP" ]; then
        n=$(iptables -t nat -S POSTROUTING 2>/dev/null | grep -c -- "-s $MGMT_NET -o $BR -j SNAT --to-source $IP")
        [ "$n" = "1" ] || { NEED=1; REASON="SNAT sai/trung ($n rule)"; }
    fi

    # resolv phai dung TAB (cspd ghi de bang space -> resolver hong)
    grep -q "$TAB" /var/tmp/default_resolv.conf 2>/dev/null || { NEED=1; REASON="default_resolv.conf mat TAB"; }
    grep -q "$TAB" /var/tmp/wancid_realname_map.conf 2>/dev/null || { NEED=1; REASON="wancid_realname_map.conf mat TAB"; }
    DNS=$(cat $DNSFILE 2>/dev/null)
    if [ -n "$DNS" ]; then
        grep -q "nameserver${TAB}$DNS" /var/tmp/default_resolv.conf 2>/dev/null || \
            { NEED=1; REASON="DNS trong resolv khac cau hinh ($DNS)"; }
        for p in udp tcp; do
            n=$(iptables -t nat -S PREROUTING 2>/dev/null | grep -c -- "-s $MGMT_NET -i $BR -p $p -m $p --dport 53 -j DNAT --to-destination $DNS")
            [ "$n" = "1" ] || { NEED=1; REASON="DNAT DNS $p sai/trung ($n rule)"; }
        done
    fi

    # mat ket noi upstream? ARP gateway that bai 2 lan lien tiep -> do lai het
    if [ "$NEED" = "0" ] && [ -n "$GW" ]; then
        my=$(cat /sys/class/net/$BR/address 2>/dev/null)
        r=$(arping -c 1 -w 2 -I $BR $GW 2>/dev/null | sed -n 's/.*Unicast reply from [0-9.]* \[\([0-9A-Fa-f:]*\)\].*/\1/p' | grep -vi "^$my$" | sed -n 1p)
        if [ -z "$r" ]; then
            FAIL=$((FAIL+1))
            log "khong ARP duoc $GW (lan $FAIL)"
            if [ "$FAIL" -ge 2 ]; then
                NEED=1; REASON="mat ket noi upstream -> do lai gateway/subnet/IP"
                FAIL=0
                rm -f $CONF
            fi
        else
            FAIL=0
        fi
    fi

    if [ "$NEED" = "1" ]; then
        log "$REASON -> chay lai apply.sh"
        /bin/sh $F/apply.sh
    fi
done
