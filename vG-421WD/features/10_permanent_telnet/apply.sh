#!/bin/sh
# Feature 10: keep permanent telnet access (same as the original boot hook).
/usr/bin/sys statevalue 1 >> /data/boot.log 2>&1
exit 0
