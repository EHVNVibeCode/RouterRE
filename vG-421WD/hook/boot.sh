#!/bin/sh
# Boot dispatcher — gọi lần lượt mọi module start.sh trong modules/
HOOK_ROOT=/data/hook
. $HOOK_ROOT/lib/common.sh

log "[boot] hook fired $(date)"

for m in $MODULES/*/start.sh; do
    [ -f "$m" ] || continue
    log "[boot] start $m"
    /bin/sh "$m" >> "$LOG_FILE" 2>&1
done

log "[boot] all modules done"
exit 0
