#!/bin/sh
# 90_crashlog/daemon.sh - ghi health + kernel log, buffer RAM (/tmp), flush flash moi vong.
# Luu y: busybox tren router KHONG co applet dmesg -> doc /proc/kmsg.
# /proc/kmsg chi cho 1 reader: phai kill -9 reader truoc khi vong sau doc tiep.
BASE=/usercfg/crashlog
BUF=/tmp/crashlog_buf
mkdir -p "$BASE" "$BUF"

flush() {
    for f in health.log kmsg.txt; do
        [ -s "$BUF/$f" ] || continue
        if [ -f "$BASE/$f" ]; then
            cat "$BASE/$f" "$BUF/$f" > "$BASE/$f.t" && mv "$BASE/$f.t" "$BASE/$f"
        else
            cp "$BUF/$f" "$BASE/$f"
        fi
    done
    : > "$BUF/health.log"
    : > "$BUF/kmsg.txt"
    for f in health.log kmsg.txt; do
        [ -f "$BASE/$f" ] || continue
        n=$(wc -l < "$BASE/$f")
        if [ "$n" -gt 4000 ]; then
            awk -v k=3000 '{a[NR%k]=$0} END{for(i=NR-k+1;i<=NR;i++) if(i>0) print a[i%k]}' "$BASE/$f" > "$BASE/$f.t" && mv "$BASE/$f.t" "$BASE/$f"
        fi
    done
    cat /proc/uptime > "$BASE/uptime_last.txt"
}

: > "$BUF/health.log"
: > "$BUF/kmsg.txt"
while true; do
    printf '%s up=%s free=%s conn=%s load=%s\n' \
        "$(date '+%F %T')" \
        "$(awk '{print int($1)}' /proc/uptime)" \
        "$(awk '/MemFree/{print $2}' /proc/meminfo)" \
        "$(cat /proc/sys/net/netfilter/nf_conntrack_count 2>/dev/null)" \
        "$(cut -d' ' -f1-3 /proc/loadavg)" >> "$BUF/health.log"
    cat /proc/kmsg >> "$BUF/kmsg.txt" 2>/dev/null &
    CP=$!
    sleep 3
    kill -9 $CP 2>/dev/null
    flush
    sleep 27
done
