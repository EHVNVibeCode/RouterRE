#!/bin/sh
# Fiber PON is broken. The ONT is on the ZTE LAN (192.168.2.253/24) with a
# persistent primary IP 192.168.2.254 set in the web UI. This script only has
# to keep the default route and DNS alive; run it from /data/payload.sh at boot.
LOG=/data/lan_client.log
PID=/var/run/lan_static.pid

# Only one keeper instance.
if [ -f "$PID" ]; then
    _old=$(cat "$PID" 2>/dev/null)
    [ -n "$_old" ] && [ "$_old" != "$$" ] && kill "$_old" 2>/dev/null
fi
echo $$ > "$PID" 2>/dev/null
echo "$(date) [lan_static] keeper started" >> "$LOG"

# The ONT must not hand out 192.168.111.x on the ZTE segment.
( for i in 1 2 3 4 5 6 7 8; do
      killall udhcpd 2>/dev/null
      sleep 5
  done ) >>"$LOG" 2>&1 &

# Wait until br0 really has the address (firmware brings it up after boot).
i=0
while [ $i -lt 24 ]; do
    ip addr show dev br0 2>/dev/null | grep -q "inet 192.168.2.254/" && break
    sleep 5
    i=$((i+1))
done

# Re-apply forever: firmware rewrites /etc/resolv.conf and can drop the route.
while true; do
    ip addr show dev br0 2>/dev/null | grep -q "inet 192.168.2.254/" || \
        ip addr add 192.168.2.254/24 dev br0 >>"$LOG" 2>&1
    route -n 2>/dev/null | grep -q "192.168.2.253" || {
        route del default 2>/dev/null
        route add default gw 192.168.2.253 br0 >>"$LOG" 2>&1
    }
    grep -q "nameserver 8.8.8.8" /etc/resolv.conf 2>/dev/null || {
        { echo "nameserver 192.168.2.253"; echo "nameserver 8.8.8.8"; } > /etc/resolv.conf
    }
    sleep 30
done
