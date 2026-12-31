#!/bin/sh
# Boot feature 40_datanro: start BusyBox crond for scheduled DataNRO runs
# (06:00, 14:00, 22:00 local time CXT-07:00).

FEATURE_DIR=/data/features/40_datanro
# Shared crondir (also holds ehvnbot watchdog), matches the live router.
CRON_DIR=/data/crontabs
CONF_FILE="${DATANRO_CONF:-/data/datanro.conf}"
LOG=/data/datanro_cron.log

mkdir -p "$CRON_DIR"
chmod 755 "$FEATURE_DIR/run.sh" 2>/dev/null || true
chmod 600 "$CRON_DIR/admin" 2>/dev/null || true
[ -f "$CONF_FILE" ] || echo "[40_datanro] $(date) warn: $CONF_FILE missing" >> "$LOG"

# Ensure we don't start duplicate crond instances for this crondir
if ps 2>/dev/null | grep "[c]rond -c $CRON_DIR" >/dev/null 2>&1; then
    echo "[40_datanro] $(date) crond already running" >> "$LOG"
    exit 0
fi

crond -c "$CRON_DIR" -b
rc=$?
echo "[40_datanro] $(date) crond started rc=$rc" >> "$LOG"
exit $rc
