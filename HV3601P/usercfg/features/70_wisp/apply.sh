#!/bin/sh
# 70_wisp/apply.sh - chay mot lan luc boot, khoi dong watchdog.
. /usercfg/features/70_wisp/common.sh

PIDF=/var/tmp/wisp.wd.pid

wlog "=== apply begin ==="

# Cho apcli0 associate (wifi driver khoi dong cham)
if wisp_ensure_assoc_full; then
    wisp_net && wlog "apply OK (WAN=$WANIP gw=$GW LAN=$LANIP NAT=ON)" || wlog "ERR: wisp_net that bai"
else
    wlog "WARN: chua associate duoc $WAN luc boot, de watchdog thu lai"
fi

# Watchdog: chay moi 15s de sua cac thay doi cua vendor (br0/route/DHCP) va ket noi lai
if [ -f "$PIDF" ] && kill -0 $(cat "$PIDF") 2>/dev/null; then
    wlog "watchdog da chay pid=$(cat $PIDF)"
else
    setsid /bin/sh /usercfg/features/70_wisp/watchdog.sh >/dev/null 2>&1 &
    echo $! > "$PIDF"
    wlog "watchdog bat dau pid=$!"
fi
exit 0
