#!/bin/sh
# 65_wisp/watchdog.sh - giu WISP on din (vendor co the dua apcli0 vao lai br0).
. /usercfg/features/65_wisp/common.sh

wlog "watchdog start"
while true; do
    sleep 15
    if wisp_up; then
        wisp_net || wlog "re-apply that bai"
    else
        # mat ket noi: thu ket noi lai, khong doi watchdog khac
        wisp_ensure_assoc >/dev/null 2>&1
    fi
done
