"""Bật telnet trong config_reloaded.xml (theo cấu hình config_H196A_open_telnet.bin)."""
import os

p = r"Z:\VMShare\Router\H196A\config_reloaded.xml"
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
t = raw.decode("utf-8").replace("\r\n", "\n")

old = (
    '<Tbl name="TelnetCfg" RowCount="1">\n'
    '<Row No="0">\n'
    '<DM name="TS_Enable" val="0"/>\n'
    '<DM name="Wan_Enable" val="0"/>\n'
    '<DM name="Lan_Enable" val="0"/>\n'
)
new = (
    '<Tbl name="TelnetCfg" RowCount="1">\n'
    '<Row No="0">\n'
    '<DM name="TS_Enable" val="1"/>\n'
    '<DM name="Wan_Enable" val="0"/>\n'
    '<DM name="Lan_Enable" val="1"/>\n'
)
if t.count(old) != 1:
    raise SystemExit("TelnetCfg block not found exactly once (count=%d)" % t.count(old))
t = t.replace(old, new)
if crlf:
    t = t.replace("\n", "\r\n")
open(p, "wb").write(t.encode("utf-8"))
print("patched", p, "-- TS_Enable=1, Lan_Enable=1")
