#!/bin/sh
# ============================================================
# REPEATER CONFIG - edit network values here only
# Upstream AP + rebroadcast both on 5 GHz (2.4 GHz is not usable).
# ============================================================

# Enable/disable the whole module
REPEATER_ENABLED=0

# --- Upstream (root) AP on 5 GHz ---
# SSID of the AP we capture from (the real 5G network)
UPSTREAM_SSID="VNPT CHI 5G"
UPSTREAM_PASS="<wifi-password>"

# Use 5G => AP-Client interface apclii0, runtime .dat RT2860AP_AC
UPSTREAM_BAND="5G"

# Initial radio channel for the 5 GHz radio. Do NOT use 0: the driver asserts
# in scan_ch_restore() when a scan ends with channel 0. Use a free non-DFS
# channel (36) so the rebroadcast AP stays clear of upstream channel 100.
UPSTREAM_CHANNEL=36

# Optional BSSID of upstream AP, e.g. "aa:bb:cc:dd:ee:ff"
UPSTREAM_BSSID=""

# Security of the upstream AP
AUTH_MODE="WPA2PSK"
ENCRYP_TYPE="AES"
DEFAULT_KEY_ID=0

# --- Rebroadcast (local 5 GHz AP) ---
# SSID that LAN clients will see on rai0 / br0
REBROADCAST_SSID="VNPT_CHI_REPEAT"

# 0 = only prepare driver/.dat (safe test mode)
# 1 = configure apclii0 and auto-join after WiFi is loaded
AUTO_CONNECT=0

# Timeouts (seconds)
WAIT_DRIVER=120
PAIR_WAIT=60
DHCP_WAIT=30

BRIDGE_IF="br0"
