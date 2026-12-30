#!/bin/sh
# Feature 50: disable unused subsystems on this ONT (PON and Wi-Fi hardware dead).
#
# Groups disabled:
#   1. tcpdump DNS capture: /usr/script/tcpdump_start.sh + /userfs/bin/tcpdump
#   2. PON/OMCI helpers:   /userfs/bin/omci, /userfs/bin/ponmgr,
#                          /usr/script/check_status.sh
#   3. Wi-Fi/Mesh:         svchost -c /etc/wlan.svc, svchost -c /etc/mesh.svc.
#                          NOTE: do NOT rmmod mt7615_ap; unloading this driver
#                          causes a kernel oops/reboot on this firmware. Only
#                          mask the .ko so it cannot be loaded if not loaded yet.
#
# Keeps ehvnbot, DataNRO cron, LAN/WAN, DNS/DHCP, web UI and telnet intact.
# Binaries/scripts/modules are masked with a bind mount of /dev/null so they
# cannot be started again; a small keeper loop also kills any respawns.
#
# Rollback (no reboot needed):
#   kill $(cat /var/run/trim_unused.pid) 2>/dev/null
#   for f in /userfs/bin/tcpdump /usr/script/tcpdump_start.sh \
#            /userfs/bin/omci /userfs/bin/ponmgr \
#            /usr/script/check_status.sh /lib/modules/mt7615_ap.ko \
#            /lib/libwlan_svc.so /lib/libmesh_svc.so; do
#       umount "$f" 2>/dev/null
#   done
#   # restart desired services manually, or delete this feature and reboot.
BOOTLOG=/data/boot.log
LOG=/data/trim_unused.log
PID=/var/run/trim_unused.pid

MASK="/userfs/bin/tcpdump /usr/script/tcpdump_start.sh
      /userfs/bin/omci /userfs/bin/ponmgr /usr/script/check_status.sh
      /lib/modules/mt7615_ap.ko /lib/libwlan_svc.so /lib/libmesh_svc.so"

log() {
    echo "[50_trim_unused] $(date) $*" >> "$LOG"
}

mask_files() {
    for f in $MASK; do
        [ -e "$f" ] || continue
        [ -c "$f" ] && continue
        if mount -o bind /dev/null "$f" >>"$LOG" 2>&1; then
            log "masked $f"
        else
            log "ERROR: failed to mask $f"
        fi
    done
}

kill_pattern() {
    for p in $(ps 2>/dev/null | grep -v grep | grep -F "$1" | awk '{print $1}'); do
        kill -9 "$p" 2>/dev/null
        log "killed pid $p ($1)"
    done
}

disable_all() {
    # 1. tcpdump DNS capture + its shell/sleep
    kill_pattern 'tcpdump_start.sh'
    killall -9 tcpdump 2>/dev/null
    kill_pattern 'sleep 3600'

    # 2. PON/OMCI helpers
    kill_pattern '/userfs/bin/omci'
    kill_pattern '/userfs/bin/ponmgr'
    kill_pattern 'check_status.sh'

    # 3. Wi-Fi/Mesh service hosts (never rmmod mt7615_ap here)
    kill_pattern '/etc/wlan.svc'
    kill_pattern '/etc/mesh.svc'
}

# Stop a previous keeper (manual re-run or repeated apply).
if [ -f "$PID" ]; then
    old=$(cat "$PID" 2>/dev/null)
    [ -n "$old" ] && [ "$old" != "$$" ] && kill "$old" 2>/dev/null
fi

mask_files
disable_all
echo "[50_trim_unused] $(date) applied to $BOOTLOG" >> "$BOOTLOG"
log "initial pass done"

# Keeper: fast polling for the first 2 minutes, then once per minute.
(
    trap '' HUP
    n=0
    while true; do
        disable_all >/dev/null 2>&1
        if [ "$n" -lt 12 ]; then
            sleep 10
        else
            sleep 60
        fi
        n=$((n + 1))
    done
) </dev/null >>"$LOG" 2>&1 &
echo $! > "$PID"

exit 0
