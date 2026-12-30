#!/bin/sh
# 90_crashlog/daemon.sh - ghi health chi tiet moi 5s TRUC TIEP vao flash + sync.
# Dung khi router "sap mem" (den sang, mat dashboard/telnet): dong cuoi cung
# chinh la thoi diem he thong ngung phuc vu.
BASE=/usercfg/crashlog
LOG=$BASE/health.log
LIMIT=3000
mkdir -p "$BASE"

PREV_IDLE=0
PREV_TOTAL=0
TICK=0
while true; do
    # CPU: idle+iowait va tong jiffies
    set -- $(awk '/^cpu /{print $2,$3,$4,$5,$6,$7,$8,$9}' /proc/stat)
    IDLE=$(( ${4:-0} + ${6:-0} ))
    TOTAL=$(( ${1:-0}+${2:-0}+${3:-0}+${4:-0}+${5:-0}+${6:-0}+${7:-0}+${8:-0} ))
    D_IDLE=$(( IDLE - PREV_IDLE ))
    D_TOT=$(( TOTAL - PREV_TOTAL ))
    if [ "$D_TOT" -gt 0 ]; then CPUPCT=$(( D_IDLE * 100 / D_TOT )); else CPUPCT=100; fi
    PREV_IDLE=$IDLE
    PREV_TOTAL=$TOTAL

    # port 80 (0x0050) va telnet 23 (0x0017) con LISTEN khong
    HTTPD=$(grep -ci ':0050 ' /proc/net/tcp 2>/dev/null)
    TELNET=$(grep -ci ':0017 ' /proc/net/tcp 2>/dev/null)

    # wifi/ethernet: trang thai link + byte tx/rx
    W0=$(awk -F'[: ]+' '/wlan0:/{print $3"/"$11}' /proc/net/dev 2>/dev/null)
    CLI=$(awk -F'[: ]+' '/apcli0:/{print $3"/"$11}' /proc/net/dev 2>/dev/null)
    WLQ=$(awk '/wlan0|apcli0/{printf "%s=%s ", $1, $3}' /proc/net/wireless 2>/dev/null)

    printf '%s up=%s free=%s conn=%s load=%s cpu=%s httpd=%s tel=%s w0=%s cli=%s %s\n' \
        "$(date '+%F %T')" \
        "$(awk '{print int($1)}' /proc/uptime)" \
        "$(awk '/MemFree/{print $2}' /proc/meminfo)" \
        "$(cat /proc/sys/net/netfilter/nf_conntrack_count 2>/dev/null)" \
        "$(cut -d' ' -f1-3 /proc/loadavg)" \
        "$CPUPCT" "$HTTPD" "$TELNET" "$W0" "$CLI" "$WLQ" >> "$LOG"
    cat /proc/uptime > "$BASE/uptime_last.txt"
    sync
    TICK=$((TICK + 1))
    if [ $((TICK % 240)) -eq 0 ]; then
        N=$(wc -l < "$LOG")
        if [ "$N" -gt "$LIMIT" ]; then
            awk -v k="$LIMIT" '{a[NR%k]=$0} END{for(i=NR-k+1;i<=NR;i++) if(i>0) print a[i%k]}' "$LOG" > "$LOG.t" && mv "$LOG.t" "$LOG"
        fi
    fi
    sleep 5
done
