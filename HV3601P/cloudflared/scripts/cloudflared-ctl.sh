#!/bin/sh
# cloudflared-ctl.sh - start/stop/status cloudflared on BusyBox (HV3601P V9.2)
#
#   ./cloudflared-ctl.sh start|stop|restart|status|log
#
# Env overrides:
#   BIN      /mnt/other/cloudflared
#   TOKEN    /mnt/other/cf.token            (cloudflared tunnel token ... > file)
#   CA       /mnt/other/ca-certificates.crt (Mozilla CA bundle, required)
#   LOGFILE  /var/tmp/cloudflared.log       (tmpfs: avoid flash wear)
#   PIDFILE  /var/tmp/cloudflared.pid
#   PROTO    auto | quic | http2            (http2 is usually faster on this CPU)
#   EXTRA    extra args, e.g. EXTRA="--metrics 127.0.0.1:20241"

set -u

BIN="${BIN:-/mnt/other/cloudflared}"
TOKEN="${TOKEN:-/mnt/other/cf.token}"
CA="${CA:-/mnt/other/ca-certificates.crt}"
LOGFILE="${LOGFILE:-/var/tmp/cloudflared.log}"
PIDFILE="${PIDFILE:-/var/tmp/cloudflared.pid}"
PROTO="${PROTO:-auto}"
LOGLEVEL="${LOGLEVEL:-info}"
EXTRA="${EXTRA:-}"

is_running() {
    [ -f "$PIDFILE" ] || return 1
    pid=$(cat "$PIDFILE" 2>/dev/null)
    [ -n "$pid" ] || return 1
    kill -0 "$pid" 2>/dev/null
}

# BusyBox 1.17.2 on this router has no head/tail/sort -> use awk.
show_last() {
    n="$1"
    file="$2"
    awk -v n="$n" '{ buf[NR % n] = $0 } END {
        start = NR - n + 1; if (start < 1) start = 1;
        for (i = start; i <= NR; i++) print buf[i % n]
    }' "$file"
}

start() {
    if is_running; then
        echo "already running (pid $(cat "$PIDFILE"))"
        return 0
    fi
    [ -x "$BIN" ] || { echo "error: $BIN missing/not executable"; return 1; }
    [ -f "$TOKEN" ] || { echo "error: $TOKEN missing (cloudflared tunnel token <uuid> > $TOKEN)"; return 1; }

    if [ -f "$CA" ]; then
        SSL_CERT_FILE="$CA"
        export SSL_CERT_FILE
    else
        echo "warning: $CA not found - TLS may fail (set CA=/path/to/ca-bundle.crt)"
    fi

    year=$(date +%Y)
    if [ "$year" -lt 2024 ] 2>/dev/null; then
        echo "warning: clock reads $year - TLS will fail until NTP sync (ntpclient -s -h pool.ntp.org)"
    fi

    echo "starting: $BIN tunnel run --protocol $PROTO (log: $LOGFILE)"
    # shellcheck disable=SC2086
    "$BIN" tunnel run --token-file "$TOKEN" --protocol "$PROTO" \
        --logfile "$LOGFILE" --loglevel "$LOGLEVEL" $EXTRA &
    echo $! > "$PIDFILE"

    sleep 3
    if is_running; then
        echo "started, pid $(cat "$PIDFILE")"
        return 0
    fi
    echo "failed to start, last log lines:"
    [ -f "$LOGFILE" ] && show_last 5 "$LOGFILE" 2>/dev/null
    rm -f "$PIDFILE"
    return 1
}

stop() {
    if ! is_running; then
        echo "not running"
        rm -f "$PIDFILE"
        return 0
    fi
    pid=$(cat "$PIDFILE")
    echo "stopping pid $pid ..."
    kill "$pid" 2>/dev/null
    i=0
    while [ $i -lt 10 ]; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
        i=$((i + 1))
    done
    if kill -0 "$pid" 2>/dev/null; then
        echo "still alive, sending KILL"
        kill -9 "$pid" 2>/dev/null
    fi
    rm -f "$PIDFILE"
    echo "stopped"
}

status() {
    if is_running; then
        echo "running, pid $(cat "$PIDFILE"), protocol=$PROTO"
        return 0
    fi
    echo "not running"
    return 1
}

case "${1:-}" in
    start)   start ;;
    stop)    stop ;;
    restart) stop; start ;;
    status)  status ;;
    log)     [ -f "$LOGFILE" ] && show_last 50 "$LOGFILE" || echo "no log at $LOGFILE" ;;
    *)       echo "usage: $0 {start|stop|restart|status|log}"; exit 2 ;;
esac
