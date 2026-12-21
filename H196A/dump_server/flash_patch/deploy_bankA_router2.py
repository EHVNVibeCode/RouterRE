#!/usr/bin/env python3
"""Deploy kernel v5 + CRC-neutral rootfs hook + boot.sh to router 2 bank A.

Writes only mtd6 (kernel1) and the hook block at rootfs A 0x1940000.
Every write is followed by a byte-for-byte TCP readback. No reboot here.
"""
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
KERNEL = "mtd6_new_v5.bin"          # 0x320000
HOOK = "rootfs_hook_crcneutral.bin"  # 0x20000
BOOTSH = "boot.sh"
HOOK_OFF = 0x1940000

# ELF artifacts served over HTTP
ELFS = {
    "wr_kA52.elf": build_write("/dev/mtd6", "/tmp/kA52.bin", 0),
    "rd_kA52.elf": build_dump(HOST, 9600, "main", dev_path="/dev/mtd6",
                              start=0, length=0x320000),
    "wr_hA52.elf": build_write("/dev/mtd0", "/tmp/hA52.bin", HOOK_OFF),
    "rd_hA52.elf": build_dump(HOST, 9400, "main", dev_path="/dev/mtd0",
                              start=HOOK_OFF, length=0x20000),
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
    print("GET %-28s %s" % (src, r.decode("latin1", "replace").replace("\r", "")[-70:]), flush=True)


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
    print(out.strip()[-200:], flush=True)
    expected = open(os.path.join(HERE, expected_file), "rb").read()
    got = open(part, "rb").read() if os.path.exists(part) else b""
    print("%s READBACK size=%#x expected=%#x equal=%s"
          % (label, len(got), len(expected), got == expected), flush=True)
    if got != expected:
        d = [i for i in range(min(len(got), len(expected))) if got[i] != expected[i]]
        print("  first diffs:", [hex(x) for x in d[:12]], flush=True)
    return got == expected


ok = True
# ---------- 1. kernel v5 -> mtd6 ----------
for src, dst in [(KERNEL, "/tmp/kA52.bin"), ("wr_kA52.elf", "/tmp/wkA52.elf"),
                 ("rd_kA52.elf", "/tmp/rkA52.elf")]:
    wget(src, dst)
r = cw("chmod +x /tmp/wkA52.elf; sync; /tmp/wkA52.elf; echo RC=$?; echo __END_$(echo K52)",
      tok="K52", wait=300)
print("KERNEL WRITE:", r.decode("latin1", "replace").replace("\r", "")[-200:], flush=True)
ok &= readback(9600, "/tmp/rkA52.elf", "r2_kern_readback.bin", KERNEL, "KERNEL")

# ---------- 2. hook -> rootfs A ----------
for src, dst in [(HOOK, "/tmp/hA52.bin"), ("wr_hA52.elf", "/tmp/whA52.elf"),
                 ("rd_hA52.elf", "/tmp/rhA52.elf"), (BOOTSH, "/defcfg/boot.sh")]:
    wget(src, dst)
print("LS:", cw("ls -l /tmp/hA52.bin /tmp/whA52.elf /tmp/rhA52.elf /defcfg/boot.sh")
      .decode("latin1", "replace").replace("\r", "")[-300:], flush=True)
print("boot.sh:", cw("cat /defcfg/boot.sh").decode("latin1", "replace").replace("\r", "")[-250:], flush=True)
r = cw("chmod +x /defcfg/boot.sh; chmod +x /tmp/whA52.elf; sync; /tmp/whA52.elf; "
       "echo RC=$?; echo __END_$(echo H52)", tok="H52", wait=300)
print("HOOK WRITE:", r.decode("latin1", "replace").replace("\r", "")[-300:], flush=True)
ok &= readback(9400, "/tmp/rhA52.elf", "r2_hook_readback.bin", HOOK, "HOOK")

print("\n=== RESULT: %s ===" % ("ALL WRITES OK" if ok else "FAILED - DO NOT REBOOT"), flush=True)
cw("rm -f /tmp/kA52.bin /tmp/wkA52.elf /tmp/rkA52.elf /tmp/hA52.bin /tmp/whA52.elf /tmp/rhA52.elf", wait=30)
t.close()
