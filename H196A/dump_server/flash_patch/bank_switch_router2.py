#!/usr/bin/env python3
"""Invalidate or restore router 2 bank A header (128 KB block @0x1960000).

  python bank_switch_router2.py invalidate   # zero kernel CRC @+0x3C -> fallback to bank B
  python bank_switch_router2.py restore      # restore full header -> bank A valid again

Readback is byte-for-byte. No reboot here.
"""
import os
import subprocess
import sys
import time

HERE = r"Z:\VMShare\Router\H196A\dump_server"
BASE = r"Z:\VMShare\Router\H196A"
sys.path.insert(0, HERE)
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login
from make_dump_elf import build as build_dump
from make_mtd_write_elf import build as build_write

HOST, ROUTER = "192.168.55.2", "192.168.55.1"
HTTP = "192.168.55.2:8000"
HDR_OFF, HDR_LEN = 0x1960000, 0x20000
SOURCE = os.path.join(BASE, "backups/router2/H196A_55_after_bankA.bin")

mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode not in ("invalidate", "restore"):
    print("usage: bank_switch_router2.py invalidate|restore")
    sys.exit(2)

full = open(SOURCE, "rb").read()[HDR_OFF:HDR_OFF + HDR_LEN]
assert len(full) == HDR_LEN
assert full[0x3C:0x40] == bytes.fromhex("5363882f"), full[0x3C:0x40].hex()
block = bytearray(full)
if mode == "invalidate":
    block[0x3C:0x40] = b"\x00" * 4
    prefix = "inv"
else:
    prefix = "res"
outimg = "r2_hdrA_%s.bin" % prefix
open(os.path.join(HERE, outimg), "wb").write(bytes(block))

wr = "wr_hdrA_%s52.elf" % prefix
rd = "rd_hdrA_%s52.elf" % prefix
open(os.path.join(HERE, wr), "wb").write(build_write("/dev/mtd0", "/tmp/hdr52.bin", HDR_OFF))
open(os.path.join(HERE, rd), "wb").write(build_dump(HOST, 9703, "main", dev_path="/dev/mtd0",
                                                    start=HDR_OFF, length=HDR_LEN))
print("prepared %s, %s (%s)" % (outimg, wr, mode), flush=True)

t = login(ROUTER, "admin", "<password>")


def cw(cmd, tok="AB", wait=180):
    t.send("%s; echo __OK_$(echo %s)\n" % (cmd, tok))
    return t.read_until(["__OK_" + tok], idle=0.5, total=wait)


for src, dst in [(outimg, "/tmp/hdr52.bin"), (wr, "/tmp/wh52.elf"), (rd, "/tmp/rh52.elf")]:
    cw("rm -f %s; wget -O %s http://%s/%s 2>&1" % (dst, dst, HTTP, src))
r = cw("chmod +x /tmp/wh52.elf; sync; /tmp/wh52.elf; echo RC=$?; echo __END_$(echo SW52)", tok="SW52")
print("WRITE:", r.decode("latin1", "replace").replace("\r", "")[-140:], flush=True)

part = os.path.join(HERE, "r2_hdrA_%s_readback.bin" % prefix)
if os.path.exists(part):
    os.remove(part)
recv = subprocess.Popen([sys.executable, "recv_tcp.py", part, "9703", hex(HDR_LEN)],
                        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(0.7)
cw("chmod +x /tmp/rh52.elf; sync; /tmp/rh52.elf", wait=180)
out, _ = recv.communicate(timeout=120)
print(out.strip()[-100:], flush=True)
got = open(part, "rb").read() if os.path.exists(part) else b""
print("READBACK equal=%s size=%#x" % (got == bytes(block), len(got)), flush=True)
print("LIVE +0x3C:", cw("hexdump -C -s 0x196003C -n 4 /dev/mtd0")
      .decode("latin1", "replace").replace("\r", "")[-110:], flush=True)
cw("rm -f /tmp/hdr52.bin /tmp/wh52.elf /tmp/rh52.elf", wait=30)
t.close()
