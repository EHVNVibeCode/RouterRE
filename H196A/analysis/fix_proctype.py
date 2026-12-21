"""Copy TelnetCfg.ProcType=0 từ config mở telnet gốc sang config hiện tại."""
import os

p = r"Z:\VMShare\Router\H196A\config_reloaded.xml"
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
t = raw.decode("utf-8").replace("\r\n", "\n")

i = t.find('<Tbl name="TelnetCfg"')
if i < 0:
    raise SystemExit("TelnetCfg not found")
j = t.find("</Tbl>", i) + len("</Tbl>")
block = t[i:j]

old = '<DM name="ProcType" val="1"/>'
new = '<DM name="ProcType" val="0"/>'
if block.count(old) != 1:
    raise SystemExit("ProcType=1 not found exactly once in TelnetCfg (count=%d)" % block.count(old))
block = block.replace(old, new)
t = t[:i] + block + t[j:]

if crlf:
    t = t.replace("\n", "\r\n")
open(p, "wb").write(t.encode("utf-8"))
print("patched TelnetCfg.ProcType = 0 (root shell)")
