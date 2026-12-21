#!/bin/sh
# Persistent boot payload for the broken-fiber vG-421WD.
# The LAN IP 192.168.2.254 is set in the web UI (persistent). This keeper keeps
# the default route and DNS alive after every boot.
if [ -f /data/lan_static.sh ]; then
    ( trap '' HUP; /bin/sh /data/lan_static.sh >> /data/boot.log 2>&1 ) &
fi
exit 0
