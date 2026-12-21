#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tai ELF mo rong mtd11 (dia chi P3) len router, cap nhat usercfg, test."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                'Router_final_HV3601P', 'tools'))
from tnclient import login  # noqa: E402

CMDS = [
    'rm -f /var/tmp/mtd11_patch_p3.elf',
    'cd /var/tmp && tftp -g -r mtd11_patch_p3.elf 192.168.22.1 && ls -l mtd11_patch_p3.elf',
    'cp /var/tmp/mtd11_patch_p3.elf /usercfg/features/10_mtd11/mtd11_patch.elf && chmod 755 /usercfg/features/10_mtd11/mtd11_patch.elf',
    'cp /var/tmp/mtd11_patch_p3.elf /tmp/m11.elf && chmod 755 /tmp/m11.elf && /tmp/m11.elf; echo M11RC=$?',
    'grep other /proc/mtd',
    'umount /mnt/other; mount -t jffs2 /dev/mtdblock11 /mnt/other; df -k /mnt/other',
]


def main():
    t = login('192.168.22.253', 'admin', 'admin')
    try:
        for c in CMDS:
            t.send(c + '; echo __C__\n')
            time.sleep(0.3)
            r = t.read_until([b'__C__'], idle=0.8, total=120)
            print('=== %s ===' % c)
            print(r.decode('latin1', 'replace'))
    finally:
        t.close()


if __name__ == '__main__':
    main()
