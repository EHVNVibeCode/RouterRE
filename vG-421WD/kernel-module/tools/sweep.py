#!/usr/bin/env python3
"""Sweep partition lengths: patch source, build, upload, insmod, report."""
import os, subprocess, time, telnetlib, sys

BASE = r"Z:\VMShare\Router\vG-421WD\kernel-module"
SRC = os.path.join(BASE, "src", "mtdadd.c")
KO = os.path.join(BASE, "build", "mtdadd.ko")
HOST, USER, PASS = "192.168.2.254", "admin", "<telnet-password>"

lengths = [0x05000000, 0x06000000, 0x06800000, 0x06F00000]
names = ['5', '6', '7', '8']

def run_cmd(cmds, wait=1.0):
    tn = telnetlib.Telnet(HOST, 23, timeout=15)
    tn.read_until(b"login:", 10); tn.write(USER.encode() + b"\n")
    tn.read_until(b"Password:", 10); tn.write(PASS.encode() + b"\n")
    time.sleep(1.2)
    try: tn.read_very_eager()
    except Exception: pass
    out = b""
    for c in cmds:
        tn.write(c.encode() + b"\n"); time.sleep(wait)
        try: out += tn.read_very_eager()
        except Exception: pass
    tn.write(b"exit\n")
    return out.decode("utf-8", "replace")

src0 = open(SRC, "r", encoding="utf-8").read()
for length, nm in zip(lengths, names):
    s = src0
    s = s.replace("#define MOD_NAME_LAST '5'", "#define MOD_NAME_LAST '%s'" % nm)
    s = s.replace("#define PART_LENGTH   0x04000000LL", "#define PART_LENGTH   0x%08XLL" % length)
    open(SRC, "w", encoding="utf-8").write(s)
    r = subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", "build.ps1"],
                       cwd=BASE, capture_output=True, text=True)
    if r.returncode != 0:
        print("BUILD FAIL", hex(length), r.stderr[-500:]); continue
    out = run_cmd([
        "wget -q -O /tmp/mtdadd.ko http://192.168.2.2:8000/mtdadd.ko",
        "insmod /tmp/mtdadd.ko; echo RC=$?",
        "grep storage /proc/mtd",
    ])
    line = [x for x in out.splitlines() if x.startswith("RC=")]
    part = [x for x in out.splitlines() if "storage" in x]
    print("len=0x%08X (%d MB) %s %s" % (length, length//1024//1024,
          line[-1] if line else "RC?", part[-1] if part else "NO PART"))
open(SRC, "w", encoding="utf-8").write(src0)
