#!/bin/sh
# Tiện ích chung cho mọi module — KHÔNG sửa ở đây
HOOK_ROOT=/data/hook
MODULES=$HOOK_ROOT/modules
LOG_FILE=/data/boot.log

log() { echo "$*" >> "$LOG_FILE"; }

# wait_for <seconds> <condition command>
wait_for() {
    _w_secs=$1; shift
    _w_i=0
    while [ $_w_i -lt $_w_secs ]; do
        "$@" >/dev/null 2>&1 && return 0
        _w_i=$((_w_i + 1))
        sleep 1
    done
    return 1
}
