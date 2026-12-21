#!/bin/sh
# Persistent boot hook - Viettel vG-421WD (feature based).
# /data on this ONT is equivalent to /usercfg on the HV3601P.
# Every subdirectory of /data/features that contains apply.sh is applied,
# in numeric/lexical order, at boot.
LOG=/data/boot.log
echo "[boot] $(date) hook fired" >> "$LOG"

if [ -d /data/features ]; then
    for d in /data/features/*; do
        [ -d "$d" ] || continue
        [ -f "$d/apply.sh" ] || continue
        echo "[boot] apply feature: $(basename "$d")" >> "$LOG"
        /bin/sh "$d/apply.sh" >> "$LOG" 2>&1
    done
fi
exit 0
