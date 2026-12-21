#!/usr/bin/env python3
"""Patch router 2 bank B: kernel v5 @0x2000000 + hook @0x3240000, readback each."""
import os
import subprocess
import sys
import time

HERE = r"Z:\VMShare\Router\H196A\dump_server"
sys.path.insert(0, HERE)
sys.path.insert(0, r"Z:\VMShare\Router\HV3601P\Router_final_HV3601P\tools")
from tnclient import login
from make_dump_elf import build as build_dump
from make_mtd_write_elf import build as build_write

HOST = "192.168.55.2"
ROUTER = "192.168.55.1"
HTTP = "192.168.55.2:8000"
KERNEL = "mtd6_new_v5.bin"
HOOK = "rootfs_hook_crcneutral.bin"
KB_OFF, HB_OFF = 0x2000000, 0x3240000

ELFS = {
    "wr_kB52.elf": build_write("/dev/mtd0", "/tmp/kB52.bin", KB_OFF),
    "rd_kB52.elf": build_dump(HOST, 9700, "main", dev_path="/dev/mtd0",
                              start=KB_OFF, length=0x320000),
    "wr_hB52.elf": build_write("/dev/mtd0", "/tmp/hB52.bin", HB_OFF),
    "rd_hB52.elf": build_dump(HOST, 9701, "main", dev_path="/dev/mtd0",
                              start=HB_OFF, length=0x20000),
}
for name, blob in ELFS.items():
    open(os.path.join(HERE, name), "wb").write(blob)
    print("generated %-12s %d bytes" % (name, len(blob)), flush=True)

t = login(ROUTER, "admin", "<password>")


def cw(cmd, tok="AB", wait=300):
    t.send("%s; echo __OK_$(echo %s)\n" % (cmd, tok))
    return t.read_until(["__OK_" + tok], idle=0.5, total=wait)


def wget(src, dst):
    r = cw("rm -f %s; wget -O %s http://%s/%s 2>&1" % (dst, dst, HTTP, src))
    print("GET %-28s %s" % (src, r.decode("latin1", "replace").replace("\r", "")[-60:]), flush=True)


def readback(port, elf, outfile, expected_file, label):
    part = os.path.join(HERE, outfile)
    if os.path.exists(part):
        os.remove(part)
    recv = subprocess.Popen([sys.executable, "recv_tcp.py", part, str(port),
                             hex(os.path.getsize(os.path.join(HERE, expected_file)))],
                            cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(0.7)
    cw("chmod +x %s; sync; %s" % (elf, elf), wait=240)
    out, _ = recv.communicate(timeout=240)
    print(out.strip()[-160:], flush=True)
    expected = open(os.path.join(HERE, expected_file), "rb").read()
    got = open(part, "rb").read() if os.path.exists(part) else b""
    print("%s READBACK size=%#x expected=%#x equal=%s"
          % (label, len(got), len(expected), got == expected), flush=True)
    if got != expected:
        d = [i for i in range(min(len(got), len(expected))) if got[i] != expected[i]]
        print("  first diffs:", [hex(x) for x in d[:12]], flush=True)
    return got == expected


ok = True
# kernel B
for src, dst in [(KERNEL, "/tmp/kB52.bin"), ("wr_kB52.elf", "/tmp/wkB52.elf"),
                 ("rd_kB52.elf", "/tmp/rkB52.elf")]:
    wget(src, dst)
r = cw("chmod +x /tmp/wkB52.elf; sync; /tmp/wkB52.elf; echo RC=$?; echo __END_$(echo KB52)",
      tok="KB52", wait=300)
print("KERNEL B WRITE:", r.decode("latin1", "replace").replace("\r", "")[-150:], flush=True)
ok &= readback(9700, "/tmp/rkB52.elf", "r2_kernB_readback.bin", KERNEL, "KERNEL B")

# hook B
for src, dst in [(HOOK, "/tmp/hB52.bin"), ("wr_hB52.elf", "/tmp/whB52.elf"),
                 ("rd_hB52.elf", "/tmp/rhB52.elf")]:
    wget(src, dst)
r = cw("chmod +x /tmp/whB52.elf; sync; /tmp/whB52.elf; echo RC=$?; echo __END_$(echo HB52)",
      tok="HB52", wait=300)
print("HOOK B WRITE:", r.decode("latin1", "replace").replace("\r", "")[-150:], flush=True)
ok &= readback(9701, "/tmp/rhB52.elf", "r2_hookB_readback.bin", HOOK, "HOOK B")

for c in ["hexdump -C -s 0x326003C -n 4 /dev/mtd0",
          "hexdump -C -s 0x3260048 -n 4 /dev/mtd0",
          "hexdump -C -s 0x3240000 -n 16 /dev/mtd0",
          "hexdump -C -s 0x325FFF0 -n 16 /dev/mtd0"]:
    print("=== %s ===" % c, flush=True)
    print(cw(c, wait=60).decode("latin1", "replace").replace("\r", "")[:300], flush=True)

print("\n=== RESULT: %s ===" % ("ALL OK" if ok else "FAILED - DO NOT REBOOT"), flush=True)
cw("rm -f /tmp/kB52.bin /tmp/wkB52.elf /tmp/rkB52.elf /tmp/hB52.bin /tmp/whB52.elf /tmp/rhB52.elf", wait=30)
t.close()
