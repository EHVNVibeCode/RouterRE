#!/bin/sh
# 90_crashlog - log song sot reboot, ghi truc tiep ra flash (/usercfg/crashlog).
# Chay tu /usercfg/boot.sh moi boot. /mnt/other chi la RAM nen KHONG dung.
BASE=/usercfg/crashlog
FEAT=/usercfg/features/90_crashlog
LOG=/usercfg/boot.log
log(){ echo "$(date) crashlog: $*" >> "$LOG"; }

mkdir -p "$BASE"

CUR=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null)
PREV=""
[ -f "$BASE/boot_id" ] && PREV=$(cat "$BASE/boot_id" 2>/dev/null)

if [ -n "$PREV" ] && [ "$PREV" != "$CUR" ]; then
    # boot truoc ket thuc khong sach (sap mem / rut dien): luu lai log cu
    cp "$BASE/health.log" "$BASE/health_prev_crash.log" 2>/dev/null
    printf '%s CRASH prev_boot=%s uptime_cuoi=%s\n' "$(date '+%F %T')" "$PREV" "$(cat "$BASE/uptime_last.txt" 2>/dev/null)" >> "$BASE/crash_events.txt"
    log "crashlog: boot truoc ket thuc bat thuong ($PREV, uptime $(cat "$BASE/uptime_last.txt" 2>/dev/null))"
fi
echo "$CUR" > "$BASE/boot_id"
: > "$BASE/health.log"
printf '%s boot id=%s uptime=%s\n' "$(date '+%F %T')" "$CUR" "$(cat /proc/uptime)" >> "$BASE/boot_history.txt"
awk '{a[NR%201]=$0} END{for(i=NR-200;i<=NR;i++) if(i>0) print a[i%201]}' "$BASE/boot_history.txt" > "$BASE/boot_history.t" && mv "$BASE/boot_history.t" "$BASE/boot_history.txt"

[ -f "$BASE/daemon.pid" ] && kill $(cat "$BASE/daemon.pid") 2>/dev/null
setsid "$FEAT/daemon.sh" </dev/null >/dev/null 2>&1 &
echo $! > "$BASE/daemon.pid"
log "crashlog: daemon started pid $(cat "$BASE/daemon.pid" 2>/dev/null)"
exit 0
