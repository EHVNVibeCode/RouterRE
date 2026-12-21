#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ghi/hoi phuc block129 cua BANK A (offset 0x1A80000) -- chi 1 erase block.

Khong dong vao header, khong dong vao bank B, khong tu reboot.
Mac dinh: ghi ban da vá. --restore: ghi lai ban goc da backup.
"""
import argparse
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
TOOLS_FINAL = os.path.join(ROOT, 'Router_final_HV3601P', 'tools')
sys.path.insert(0, TOOLS_FINAL)

from tnclient import login  # noqa: E402
from flash_hook import push_batched, read_bytes, run_m, txt, BLK  # noqa: E402
from make_mtd_writer import build  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'out')
BACKUP = os.path.join(OUT, 'p3_backup')
OFF = 0x1A80000
HOST = '192.168.22.253'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--restore', action='store_true', help='ghi lai ban goc')
    ap.add_argument('--go', action='store_true', help='thuc su ghi (mac dinh dry-run)')
    a = ap.parse_args()

    if a.restore:
        payload = open(os.path.join(BACKUP, 'bankA_blk129.bin'), 'rb').read()
        label = 'restore'
    else:
        payload = open(os.path.join(OUT, 'p3_block129_patched.bin'), 'rb').read()
        label = 'patched'
    assert len(payload) == BLK
    print('payload: %s  len=%d  sha=%s' % (label, len(payload), sha(payload)))

    t = login(HOST, 'admin', 'admin')
    try:
        cur = read_bytes(t, '/dev/mtd0', OFF, BLK)
        print('current on flash: len=%d sha=%s' % (len(cur), sha(cur)))
        if len(cur) != BLK:
            raise SystemExit('DOC FLASH THAT BAI')
        expect = (open(os.path.join(BACKUP, 'bankA_blk129.bin'), 'rb').read()
                  if not a.restore else payload)
        if cur != expect:
            raise SystemExit('FLASH KHONG KHOP BACKUP -- DUNG LAI (co nguoi doi?)')

        if not a.go:
            print('DRY-RUN: se ghi 0x%X -> 0x%X (them --go)' % (OFF, OFF + BLK))
            return 0

        elf, _ = build(payload, OFF, '/dev/mtd0', do_erase=True,
                       erase_len=BLK, do_write=True)
        remote = '/tmp/p3_%s' % label
        print('push writer (%d bytes)...' % len(elf), flush=True)
        push_batched(t, elf, remote)
        back = read_bytes(t, remote, 0, len(elf))
        print('pullback match=%s' % (back == elf), flush=True)
        if back != elf:
            raise SystemExit('PULLBACK MISMATCH -- DUNG LAI')

        r = run_m(t, 'chmod 755 %s; sync; %s; echo WRET=$?; sync' % (remote, remote), 900)
        out = txt(r)
        print('exec:', out.strip().replace('\n', ' '), flush=True)
        if 'WRET=0' not in out:
            raise SystemExit('GHI THAT BAI -- DUNG LAI (con backup de khoi phuc)')

        got = read_bytes(t, '/dev/mtd0', OFF, BLK)
        print('readback len=%d sha=%s match=%s'
              % (len(got), sha(got), got == payload), flush=True)
        if got != payload:
            raise SystemExit('VERIFY FAILED -- DUNG LAI')
        run_m(t, 'rm -f %s' % remote, 60)
        print('GHI XONG bank A block129 (0x%X), KHONG dong header/bank B' % OFF)
        return 0
    finally:
        t.close()


if __name__ == '__main__':
    sys.exit(main())
