#!/usr/bin/env python3
"""Build/write bank-A block with kernel CRC field zeroed, then verify."""
import os
import subprocess
import sys
import time

HERE = r'Z:\VMShare\Router\H196A\dump_server'
BASE = r'Z:\VMShare\Router\H196A'
sys.path.insert(0, HERE)
sys.path.insert(0, r'Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools')
from make_mtd_write_elf import build as build_wr
from make_dump_elf import build as build_rd
from tnclient import login

cur = open(os.path.join(BASE, 'H196A_bankB_patched.bin'), 'rb').read()
blk = bytearray(cur[0x1960000:0x1980000])
assert blk[0x3C:0x40] == bytes.fromhex('5363882f')
blk[0x3C:0x40] = b'\x00' * 4
open(os.path.join(HERE, 'hdrA_badkcrc.bin'), 'wb').write(bytes(blk))
open(os.path.join(HERE, 'wr_hdrA_badkcrc.elf'), 'wb').write(
    build_wr('/dev/mtd0', '/tmp/hdr.bin', 0x1960000))
open(os.path.join(HERE, 'rd_hdrA.elf'), 'wb').write(
    build_rd('192.168.33.2', 9703, 'main', dev_path='/dev/mtd0',
             start=0x1960000, length=0x20000))

t = login('192.168.33.1', 'admin', '<password>')


def cw(cmd, tok='AB', wait=180):
    t.send('%s; echo __OK_$(echo %s)\n' % (cmd, tok))
    return t.read_until(['__OK_' + tok], idle=0.5, total=wait)


for src, dst in [('hdrA_badkcrc.bin', '/tmp/hdr.bin'),
                 ('wr_hdrA_badkcrc.elf', '/tmp/wk.elf'),
                 ('rd_hdrA.elf', '/tmp/rh.elf')]:
    cw('rm -f %s; wget -O %s http://192.168.33.2:8000/%s 2>&1' % (dst, dst, src))
r = cw('chmod +x /tmp/wk.elf; sync; /tmp/wk.elf; '
       'echo RC=$?; echo __END_$(echo KC)', tok='KC')
print('WRITE:', r.decode('latin1', 'replace').replace('\r', '')[-140:], flush=True)

part = os.path.join(HERE, 'hdrA_badkcrc_readback.bin')
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, 'recv_tcp.py', part, '9703', '0x20000'],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw('chmod +x /tmp/rh.elf; sync; /tmp/rh.elf', tok='AB')
out, _ = recv.communicate(timeout=120)
got = open(part, 'rb').read() if os.path.exists(part) else b''
exp = open(os.path.join(HERE, 'hdrA_badkcrc.bin'), 'rb').read()
print('READBACK equal=%s %s' % (got == exp, out.strip()[-80:]), flush=True)
print('LIVE:', cw('hexdump -C -s 0x196003C -n 4 /dev/mtd0').decode('latin1', 'replace').replace('\r', '')[-110:], flush=True)
cw('rm -f /tmp/hdrA_badkcrc.bin /tmp/wr_hdrA_badkcrc.elf /tmp/rd_hdrA.elf', wait=30)
t.close()
