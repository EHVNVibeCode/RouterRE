#!/bin/sh
# Feature 20: give the ONT network from the LAN cable plugged into the ZTE
# router (the fiber PON hardware is broken). The LAN IP itself is set in the
# web UI so it persists in NVRAM; this feature keeps the default route, DNS,
# and makes sure the ONT does not run a competing DHCP server.
DIR=/data/features/20_lan_network
. "$DIR/config.sh"
LOG=/data/boot.log
PID=/var/run/lan_network.pid

# Stop any keeper from the old script layout and from a previous boot.
for p in $(ps 2>/dev/null | grep '/data/lan_static.sh' | grep -v grep | awk '{print $1}'); do
    kill "$p" 2>/dev/null
done
if [ -f "$PID" ]; then
    _old=$(cat "$PID" 2>/dev/null)
    [ -n "$_old" ] && [ "$_old" != "$$" ] && kill "$_old" 2>/dev/null
fi

# Wait for br0 to be ready (firmware creates it after boot).
i=0
while [ $i -lt 24 ]; do
    ip addr show dev br0 2>/dev/null | grep -q "inet $LAN_IP/" && break
    sleep 5
    i=$((i+1))
done

# Keeper runs in background; boot.sh continues with the next feature.
( trap '' HUP
  echo $$ > "$PID"
  for n in 1 2 3 4 5 6 7 8; do
      killall udhcpd 2>/dev/null
      sleep 5
  done &
  while true; do
      ip addr show dev br0 2>/dev/null | grep -q "inet $LAN_IP/" || \
          ip addr add "$LAN_IP/$LAN_PREFIX" dev br0 >>"$LOG" 2>&1
      route -n 2>/dev/null | grep -q "$GATEWAY" || {
          route del default 2>/dev/null
          route add default gw "$GATEWAY" br0 >>"$LOG" 2>&1
      }
      grep -q "nameserver $DNS2" /etc/resolv.conf 2>/dev/null || {
          { echo "nameserver $DNS1"; echo "nameserver $DNS2"; } > /etc/resolv.conf
      }
      sleep "$KEEP_INTERVAL"
  done
) >>"$LOG" 2>&1 &
exit 0
