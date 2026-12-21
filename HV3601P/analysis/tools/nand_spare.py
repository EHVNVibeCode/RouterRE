#!/usr/bin/env python3
"""
nand_spare.py - Tach/ghep vung du lieu va vung spare (OOB) cua dump NAND.

Programmer thuong xuat dump theo 1 trong 2 kieu:

  interleaved : moi page = <page> byte data + <spare> byte OOB, lien tiep
                (2048+64 = 2112 byte/page voi NAND tren HV3601P)

  separate    : toan bo data cua chip truoc, roi toan bo OOB cua chip sau
                (data_size = n_page*page, oob_size = n_page*spare)

Script nay chuyen qua lai giua 2 kieu va dang "chi data", de cac tool
(jffs2_pack.py / build_patched_flash.py) co the xu ly nhu image thuong.

Dung:
  python nand_spare.py info  <dump> [--page 2048] [--spare 64]
  python nand_spare.py split <dump> <data_out> <oob_out>
                            [--page 2048] [--spare 64]
                            [--layout interleaved|separate|auto]
  python nand_spare.py merge <data_in> <oob_in> <dump_out>
                            [--page 2048] [--spare 64]
                            [--layout interleaved|separate]

Vi du (chip 128 MiB: 65536 page, dump co spare = 138.412.032 byte):
  python nand_spare.py split dump_with_spare.bin full_data.bin full_oob.bin
  ... xu ly full_data.bin ...
  python nand_spare.py merge full_data_patched.bin full_oob.bin out_with_spare.bin
"""
import os
import sys
import argparse


def guess_layout(size, page, spare):
    """Doan layout tu kich thuoc.

    Luu y: interleaved va 'separate' co CUNG kich thuoc
    (npage*page + npage*spare) nen khong the phan biet bang size.
    Mac dinh chon interleaved (kieu dump pho bien nhat) va canh bao.
    """
    stride = page + spare
    if size % stride:
        return None, None
    return 'interleaved', size // stride


def read_layout(path, page, spare, layout):
    size = os.path.getsize(path)
    if layout == 'auto':
        layout, npage = guess_layout(size, page, spare)
        if layout is None:
            raise SystemExit(
                'khong doan duoc layout: size=%d, page=%d, spare=%d\n'
                'thu --layout interleaved hoac --layout separate'
                % (size, page, spare))
        print('CANH BAO: --layout auto -> gia dinh "interleaved". Neu dump '
              'luu kieu "separate" (data truoc, OOB sau) hay truyen '
              '--layout separate.')
        return layout, npage
    if layout == 'interleaved':
        if size % (page + spare):
            raise SystemExit('size %d khong chia het cho %d'
                             % (size, page + spare))
        return layout, size // (page + spare)
    if size % (page + spare):
        raise SystemExit('size %d khong chia het cho %d (separate)'
                         % (size, page + spare))
    return layout, size // (page + spare)


def cmd_info(a):
    size = os.path.getsize(a.dump)
    print('file   : %s' % a.dump)
    print('size   : %d byte (0x%x)' % (size, size))
    print('page   : %d, spare: %d' % (a.page, a.spare))
    for layout in ('interleaved', 'separate'):
        if layout == 'interleaved':
            if size % (a.page + a.spare) == 0:
                n = size // (a.page + a.spare)
                print('  interleaved: %d page  -> data %d, oob %d'
                      % (n, n * a.page, n * a.spare))
        else:
            if size % (a.page + a.spare) == 0:
                n = size // (a.page + a.spare)
                print('  separate   : %d page  -> data %d, oob %d'
                      % (n, n * a.page, n * a.spare))
    if size % a.page == 0 and size % (a.page + a.spare) != 0:
        print('  chi data   : %d page (khong co OOB)' % (size // a.page))


def cmd_split(a):
    layout, npage = read_layout(a.dump, a.page, a.spare, a.layout)
    d = open(a.dump, 'rb').read()
    data = bytearray(npage * a.page)
    oob = bytearray(npage * a.spare)
    if layout == 'interleaved':
        stride = a.page + a.spare
        for i in range(npage):
            src = i * stride
            data[i * a.page:(i + 1) * a.page] = d[src:src + a.page]
            oob[i * a.spare:(i + 1) * a.spare] = d[src + a.page:src + stride]
    else:
        data[:] = d[:npage * a.page]
        oob[:] = d[npage * a.page:npage * a.page + npage * a.spare]
    open(a.data_out, 'wb').write(data)
    open(a.oob_out, 'wb').write(oob)
    print('layout  : %s, %d page' % (layout, npage))
    print('ghi     : %s (%d byte)' % (a.data_out, len(data)))
    print('ghi     : %s (%d byte)' % (a.oob_out, len(oob)))


def cmd_merge(a):
    data = open(a.data_in, 'rb').read()
    oob = open(a.oob_in, 'rb').read()
    if len(data) % a.page:
        raise SystemExit('data %d khong chia het page %d' % (len(data), a.page))
    npage = len(data) // a.page
    if len(oob) != npage * a.spare:
        raise SystemExit('oob %d != %d page * %d spare = %d'
                         % (len(oob), npage, a.spare, npage * a.spare))
    out = bytearray(npage * (a.page + a.spare))
    if a.layout == 'interleaved':
        stride = a.page + a.spare
        for i in range(npage):
            dst = i * stride
            out[dst:dst + a.page] = data[i * a.page:(i + 1) * a.page]
            out[dst + a.page:dst + stride] = oob[i * a.spare:(i + 1) * a.spare]
    else:
        out[:npage * a.page] = data
        out[npage * a.page:] = oob
    open(a.dump_out, 'wb').write(out)
    print('layout  : %s, %d page' % (a.layout, npage))
    print('ghi     : %s (%d byte, 0x%x)'
          % (a.dump_out, len(out), len(out)))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('info')
    p.add_argument('dump')
    p.add_argument('--page', default='0x800')
    p.add_argument('--spare', default='0x40')
    p.set_defaults(func=cmd_info)

    p = sub.add_parser('split')
    p.add_argument('dump')
    p.add_argument('data_out')
    p.add_argument('oob_out')
    p.add_argument('--page', default='0x800')
    p.add_argument('--spare', default='0x40')
    p.add_argument('--layout', default='auto',
                   choices=['auto', 'interleaved', 'separate'])
    p.set_defaults(func=cmd_split)

    p = sub.add_parser('merge')
    p.add_argument('data_in')
    p.add_argument('oob_in')
    p.add_argument('dump_out')
    p.add_argument('--page', default='0x800')
    p.add_argument('--spare', default='0x40')
    p.add_argument('--layout', default='interleaved',
                   choices=['interleaved', 'separate'])
    p.set_defaults(func=cmd_merge)

    a = ap.parse_args()
    a.page = int(a.page, 0)
    a.spare = int(a.spare, 0)
    a.func(a)


if __name__ == '__main__':
    main()
