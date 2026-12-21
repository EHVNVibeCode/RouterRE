#!/bin/sh
# Give the ONT internet from its LAN cable (the fiber PON hardware is broken).
# Called from /data/payload.sh at boot. Safe to run more than once.
LOG=/data/lan_client.log
echo "$(date) [lan_client] starting" >> "$LOG"

# The firmware's udhcpc only works on nas1_0; running it on br0 aborts with
# "make_option60 / get_option125_from_ITMS settings wrong". Put nas1_0 into the
# LAN bridge so its DHCP frames leave through the RJ45 ports to the other router.
brctl addif br0 nas1_0 2>>"$LOG"

# Stop the ONT's own LAN DHCP server so the other router is the only one.
# Retry in case the firmware starts it again a bit later.
( for i in 1 2 3 4 5 6 7 8; do
      killall udhcpd 2>/dev/null
      sleep 5
  done ) >>"$LOG" 2>&1 &

# Replace the firmware DHCP client with ours: it applies the lease to br0 as an
# extra address (keeps 192.168.111.1 for telnet), sets default route and DNS.
killall udhcpc 2>/dev/null
sleep 1
( trap '' HUP; udhcpc -i nas1_0 -s /data/br0_dhcp2.sh >>"$LOG" 2>&1 ) &
echo "$(date) [lan_client] udhcpc started on nas1_0 -> applies lease to br0" >> "$LOG"
exit 0
