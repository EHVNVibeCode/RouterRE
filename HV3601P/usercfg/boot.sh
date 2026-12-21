#!/bin/sh
# /usercfg/boot.sh - hook chay MOT LAN moi boot (tu /etc/inittab)
# Cau truc: moi chuc nang nam trong /usercfg/features/<ten>/apply.sh
# boot.sh chi cho he thong on dinh, goi lan luot cac apply.sh, roi restart httpd 1 lan.
LOG=/usercfg/boot.log
log(){ echo "$(date) $*" >> "$LOG"; }

log "=== boot hook $(date) ==="
log "uptime: $(cat /proc/uptime)"

# Cho cspd/multiapd/httpd on dinh (restart httpd qua som gay lag/treo)
WM_DELAY=60
n=0
while [ $n -lt 300 ]; do
    up=$(awk '{print int($1)}' /proc/uptime)
    if [ "$up" -ge "$WM_DELAY" ] && pgrep httpd >/dev/null 2>&1; then
        break
    fi
    sleep 5
    n=$((n + 5))
done
log "bat dau ap cac feature (uptime $(cat /proc/uptime))"

for d in /usercfg/features/*/; do
    [ -f "$d/apply.sh" ] || continue
    log "--- BEGIN ${d}apply.sh ---"
    /bin/sh "$d/apply.sh" >> "$LOG" 2>&1
    log "--- END rc=$? ${d}apply.sh ---"
done

# Restart httpd 1 lan de nap Lua module / JS moi
HP=$(pgrep httpd)
set -- $HP
HP=$1
if [ -n "$HP" ]; then
    log "restart httpd pid=$HP"
    kill "$HP"
    sleep 2
    cd /
    setsid /bin/httpd </dev/null >/dev/null 2>&1 &
    log "httpd da restart"
else
    log "httpd chua chay"
fi
log "=== boot hook done ==="
exit 0
