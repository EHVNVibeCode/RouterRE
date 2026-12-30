#!/bin/sh
# Feature 45: disable TR-069 (CWMP) permanently.
#
# Firmware's libcentral_ctrl_svc.so (checkTR69Process) respawns
# /userfs/bin/tr69 every ~10s regardless of Tr069Enable. Masking the binary
# with a bind mount of /dev/null stops the respawn. Also persist Tr069Enable=0.
#
# Rollback:
#   umount /userfs/bin/tr69
#   tcapi set Cwmp_Entry Tr069Enable 1
#   tcapi commit Cwmp_Entry
#   tcapi save
#   /userfs/bin/tr69 >/dev/null 2>&1 &
LOG=/data/boot.log
TARGET=/userfs/bin/tr69
TAG="[45_disable_tr69]"

# Config: disable CWMP (best effort; tcapi may not be ready very early at boot).
if [ -x /userfs/bin/tcapi ]; then
    /userfs/bin/tcapi set Cwmp_Entry Tr069Enable 0 >/dev/null 2>&1
    /userfs/bin/tcapi commit Cwmp_Entry >/dev/null 2>&1
    /userfs/bin/tcapi save >/dev/null 2>&1
fi

# Block the respawner by bind-mounting /dev/null over the tr69 binary.
if [ -e "$TARGET" ] && [ ! -c "$TARGET" ]; then
    mount -o bind /dev/null "$TARGET" >>"$LOG" 2>&1
fi
if [ -c "$TARGET" ]; then
    echo "$TAG $(date) $TARGET masked (bind /dev/null)" >>"$LOG"
else
    echo "$TAG $(date) ERROR: failed to mask $TARGET" >>"$LOG"
fi

# Kill any running instance.
killall -9 tr69 2>/dev/null
echo "$TAG $(date) tr69 killed; pid=$(pidof tr69 2>/dev/null)" >>"$LOG"
exit 0
