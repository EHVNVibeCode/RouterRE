#!/bin/sh
# Boot feature 35_time_sync: sync system clock (UTC) via NTP,
# falling back to HTTPS Date header (similar to HV3601P 80_cloudflared).
# Runs in background so it never blocks boot.

NTPCLIENT=/userfs/bin/ntpclient
CURL=/userfs/bin/curl
LOG=/tmp/time_sync.log
PIDFILE=/tmp/time_sync.pid
MIN_YEAR=2026

NTP_SERVERS="time.cloudflare.com pool.ntp.org time.google.com vn.pool.ntp.org time.windows.com"
HTTPS_URLS="https://www.google.com https://www.cloudflare.com https://discord.com"

log() {
    echo "[time_sync] $(date -u) $*" >> "$LOG"
}

is_synced() {
    [ "$(date +%Y 2>/dev/null || echo 0)" -ge "$MIN_YEAR" ]
}

sync_ntp() {
    [ -x "$NTPCLIENT" ] || return 1
    for srv in $NTP_SERVERS; do
        "$NTPCLIENT" -s -c 1 -i 3 -h "$srv" >/dev/null 2>&1
        if is_synced; then
            log "synced via NTP ($srv)"
            return 0
        fi
    done
    return 1
}

sync_https() {
    [ -x "$CURL" ] || return 1
    for url in $HTTPS_URLS; do
        hdr=$("$CURL" -skI -m 5 "$url" 2>/dev/null | grep -i '^date:' | sed 's/\r$//' | head -n 1)
        [ -n "$hdr" ] || continue
        # Example: Date: Sat, 19 Dec 2026 15:53:44 GMT
        set -- $hdr
        day=$3
        mon_name=$4
        year=$5
        hms=$6
        case "$mon_name" in
            Jan) mon=01 ;; Feb) mon=02 ;; Mar) mon=03 ;; Apr) mon=04 ;;
            May) mon=05 ;; Jun) mon=06 ;; Jul) mon=07 ;; Aug) mon=08 ;;
            Sep) mon=09 ;; Oct) mon=10 ;; Nov) mon=11 ;; Dec) mon=12 ;;
            *) continue ;;
        esac
        [ -n "$day" ] && [ -n "$year" ] && [ -n "$hms" ] || continue
        [ "${#day}" -eq 1 ] && day="0$day"
        old_ifs=$IFS
        IFS=:
        set -- $hms
        hh=$1; mm=$2; ss=$3
        IFS=$old_ifs
        [ -n "$hh" ] && [ -n "$mm" ] && [ -n "$ss" ] || continue
        # Busybox on vG-421WD uses MMDDhhmmYYYY.ss format
        if date -u -s "${mon}${day}${hh}${mm}${year}.${ss}" >/dev/null 2>&1 && is_synced; then
            log "synced via HTTPS ($url)"
            return 0
        fi
    done
    return 1
}

if is_synced; then
    log "already synced"
    exit 0
fi

# Avoid duplicate background loops
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null; then
    exit 0
fi

(
    trap "" HUP
    echo $$ > "$PIDFILE"
    i=0
    while ! is_synced && [ "$i" -lt 60 ]; do
        sync_ntp && break
        sync_https && break
        i=$((i + 1))
        sleep 5
    done
    if ! is_synced; then
        log "failed after $i attempts"
    fi
    rm -f "$PIDFILE"
) </dev/null >/dev/null 2>&1 &

exit 0
