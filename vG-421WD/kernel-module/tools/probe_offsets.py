#!/usr/bin/env python3
"""Probe which offsets accept a new runtime MTD partition, cleaning between tries."""
import os, subprocess, time, telnetlib

BASE = r"Z:\VMShare\Router\vG-421WD\kernel-module"
SRC = os.path.join(BASE, "src", "mtdaddx.c")
HOST, USER, PASS = "192.168.2.254", "admin", "<telnet-password>"
OFFSETS = [0x07000000, 0x08000000, 0x09000000, 0x0A000000,
           0x0B000000, 0x0C000000, 0x0D000000, 0x0D400000,
           0x0D600000, 0x0D700000, 0x0DDC0000]
CHARS = "01ABCDEFGHIJ"

def run(cmds, wait=0.8):
    tn = telnetlib.Telnet(HOST, 23, timeout=15)
    tn.read_until(b"login:", 10); tn.write(USER.encode()+b"\n")
    tn.read_until(b"Password:", 10); tn.write(PASS.encode()+b"\n")
    time.sleep(1.2); tn.read_very_eager()
    out = b""
    for c in cmds:
        tn.write(c.encode()+b"\n"); time.sleep(wait)
        out += tn.read_very_eager()
    tn.write(b"exit\n")
    return out.decode("utf-8", "replace")

src0 = open(SRC, "r", encoding="utf-8").read()
for off, ch in zip(OFFSETS, CHARS):
    s = src0
    s = s.replace("MOD_NAME_LAST 'z'", "MOD_NAME_LAST '%s'" % ch)
    s = s.replace('"tail3"', '"p%s"' % ch)
    import re
    s = re.sub(r"#define PART_OFFSET   0x[0-9A-F]+LL", "#define PART_OFFSET   0x%08XLL" % off, s)
    s = re.sub(r"#define PART_LENGTH   0x[0-9A-F]+LL", "#define PART_LENGTH   0x00100000LL", s)
    open(SRC, "w", encoding="utf-8").write(s)
    r = subprocess.run(["powershell","-ExecutionPolicy","Bypass","-File","build.ps1",
                        "-Src", "src\\mtdaddx.c", "-Out", "build\\mtdaddx.ko"],
                       cwd=BASE, capture_output=True, text=True)
    if r.returncode:
        print("BUILD FAIL", hex(off)); continue
    out = run(["wget -q -O /tmp/mtdaddx.ko http://192.168.2.2:8000/mtdaddx.ko",
               "insmod /tmp/mtdaddx.ko; echo RC=$?",
               "insmod /tmp/mtddelall.ko >/dev/null 2>&1"])
    rc = [x for x in out.splitlines() if x.startswith("RC=")]
    print("off=0x%08X (%3d MB) %s" % (off, off//1024//1024, rc[-1] if rc else "RC?"))
open(SRC, "w", encoding="utf-8").write(src0)
