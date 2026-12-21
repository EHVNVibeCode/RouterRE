#!/bin/sh
# Boot feature 30_storage: expose spare/unused NAND as JFFS2 under /data/storage*.
#   /data/storage   <- mtd13 (runtime partition, 104 MB, created by mtdadd.ko)
#   /data/storage1  <- mtd10 "ubifs" (32 MB, stock spare partition)
#   /data/storage2  <- mtd8  "opt0"  (8 MB, stock spare partition)
LOG=/data/boot.log
KO=/data/mtdadd.ko
DEV13=/data/devnodes/mtdblock13

echo "[storage] start $(date)" >> "$LOG"

# Load runtime partition module (self-cleans old runtime partitions, adds mtd13).
if ! grep -q '^mtdadd9 ' /proc/modules 2>/dev/null; then
    insmod "$KO" >> "$LOG" 2>&1
    echo "[storage] insmod rc=$?" >> "$LOG"
fi

# /dev is read-only squashfs; create the block node for mtd13 on /data.
mkdir -p /data/devnodes
if [ ! -e "$DEV13" ]; then
    mknod "$DEV13" b 31 13 >> "$LOG" 2>&1
    echo "[storage] mknod rc=$?" >> "$LOG"
fi

# Idempotent mount helper; JFFS2 can transiently fail to fork its GC thread
# when several partitions are mounted back-to-back, so retry a few times.
mount_one() {
    dev="$1"; mp="$2"; tag="$3"
    mkdir -p "$mp"
    if mount | grep -q " on $mp "; then
        return 0
    fi
    rc=1
    i=0
    while [ $i -lt 3 ]; do
        mount -t jffs2 -o rw "$dev" "$mp" >> "$LOG" 2>&1
        rc=$?
        [ $rc -eq 0 ] && break
        i=$((i+1))
        sleep 1
    done
    echo "[storage] $tag rc=$rc" >> "$LOG"
    return $rc
}

mount_one "$DEV13"          /data/storage  storage
mount_one /dev/mtdblock10   /data/storage1 storage1
mount_one /dev/mtdblock8    /data/storage2 storage2

echo "[storage] ready" >> "$LOG"
exit 0
