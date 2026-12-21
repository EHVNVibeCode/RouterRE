#!/bin/sh
# Mo rong phan vung 'other' (mtd11) 2MB -> 44MB trong RAM, mount /mnt/other.
LOG=/usercfg/boot.log
log(){ echo "$(date) [mtd11] $*" >> "$LOG"; }
F=/usercfg/features/10_mtd11

if [ -f "$F/mtd11_patch.elf" ]; then
    cp "$F/mtd11_patch.elf" /tmp/mtd11_patch.elf
    chmod 755 /tmp/mtd11_patch.elf
    /tmp/mtd11_patch.elf
    log "mtd11_patch rc=$?"
else
    log "ERR: mtd11_patch.elf missing"
fi
log "proc/mtd: $(grep other /proc/mtd)"

mkdir -p /mnt/other
if grep -q ' /mnt/other ' /proc/mounts; then
    log "/mnt/other da mount, bo qua"
else
    if mount -t jffs2 /dev/mtdblock11 /mnt/other 2>>"$LOG"; then
        log "mount /mnt/other OK"
    else
        log "mount /mnt/other FAILED rc=$?"
    fi
fi
exit 0
