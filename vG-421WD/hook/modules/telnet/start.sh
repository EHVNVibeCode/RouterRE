#!/bin/sh
# Module: telnet — giữ telnet vĩnh viễn (chuyển từ boot.sh cũ)
. /data/hook/lib/common.sh
log "[telnet] re-assert permanent telnet"
/usr/bin/sys statevalue 1 >> "$LOG_FILE" 2>&1
