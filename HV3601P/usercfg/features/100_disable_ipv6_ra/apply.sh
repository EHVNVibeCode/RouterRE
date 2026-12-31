#!/bin/sh
# Feature 100: disable IPv6 Router Advertisement on LAN (br0) of HV3601P.
#
# Why: 70_wisp is IPv4-only WISP (apcli0 as WAN). There is no IPv6 upstream,
# but vendor cspd still sends RA/RDNSS on br0, giving clients an IPv6 default
# route + AAAA that blackhole. Android may report "no internet" while IPv4
# works (some sites/apps work, others do not). Stop RA and disable IPv6 on br0.
#
# Rollback (no reboot needed):
#   kill $(cat /var/tmp/ra_disable.pid) 2>/dev/null
#   echo 0 > /proc/sys/net/ipv6/conf/br0/disable_ipv6
#   ip6tables -D OUTPUT -o br0 -p ipv6-icmp --icmpv6-type 134 -j DROP 2>/dev/null
#   ip6tables -D INPUT -i br0 -p ipv6-icmp --icmpv6-type 133 -j DROP 2>/dev/null
LOG=/usercfg/disable_ipv6_ra.log
PID=/var/tmp/ra_disable.pid
TAG="[100_disable_ipv6_ra]"
log(){ echo "$(date) $TAG $*" >> "$LOG"; }

apply_ra_off() {
    echo 1 > /proc/sys/net/ipv6/conf/br0/disable_ipv6 2>/dev/null
    ip6tables -C OUTPUT -o br0 -p ipv6-icmp -m icmp6 --icmpv6-type 134 -j DROP 2>/dev/null || \
        ip6tables -I OUTPUT 1 -o br0 -p ipv6-icmp -m icmp6 --icmpv6-type 134 -j DROP 2>/dev/null
    # Drop Router Solicitation from clients too, so cspd cannot be triggered
    # to answer with an RA. Harmless when IPv6 is disabled.
    ip6tables -C INPUT -i br0 -p ipv6-icmp -m icmp6 --icmpv6-type 133 -j DROP 2>/dev/null || \
        ip6tables -I INPUT 1 -i br0 -p ipv6-icmp -m icmp6 --icmpv6-type 133 -j DROP 2>/dev/null
}

apply_ra_off
log "applied: disable_ipv6=$(cat /proc/sys/net/ipv6/conf/br0/disable_ipv6 2>/dev/null) radvd_pid=$(pidof radvd 2>/dev/null)"

if [ -f "$PID" ]; then
    old=$(cat "$PID" 2>/dev/null)
    [ -n "$old" ] && [ "$old" != "$$" ] && kill "$old" 2>/dev/null
fi
(
    trap '' HUP
    while true; do
        sleep 30
        apply_ra_off
    done
) </dev/null >/dev/null 2>&1 &
echo $! > "$PID"
log "keeper pid=$!"
exit 0
