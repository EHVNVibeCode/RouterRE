#!/bin/sh
# Cài bộ hook có cấu trúc vào /data (không sửa firmware).
# Chạy trên router; PC phải đang serve thư mục vG-421WD ở cổng 8000.
B=http://192.168.111.3:8000/hook
mkdir -p /data/hook/lib /data/hook/modules/telnet /data/hook/modules/repeater
cp /data/boot.sh /data/hook/boot.legacy.sh 2>/dev/null

get() {
    _mode=$1
    _dst=$2
    _url=$B/$3
    if wget -q -O "$_dst" "$_url"; then
        chmod "$_mode" "$_dst"
        echo "OK $_dst $(wc -c < "$_dst")"
    else
        echo "FAIL $3"
        return 1
    fi
}

get 755 /data/boot.sh                              boot_delegate.sh
get 755 /data/hook/boot.sh                         boot.sh
get 755 /data/hook/lib/common.sh                   common.sh
get 755 /data/hook/modules/telnet/start.sh         modules/telnet/start.sh

get 755 /data/hook/modules/repeater/config.sh              modules/repeater/config.sh
get 755 /data/hook/modules/repeater/start.sh               modules/repeater/start.sh
get 755 /data/hook/modules/repeater/stop.sh                modules/repeater/stop.sh
get 755 /data/hook/modules/repeater/status.sh              modules/repeater/status.sh
get 755 /data/hook/modules/repeater/worker.sh              modules/repeater/worker.sh
get 755 /data/hook/modules/repeater/wlan_load_wrapper.sh   modules/repeater/wlan_load_wrapper.sh
get 755 /data/hook/modules/repeater/wlan_load_orig.sh      modules/repeater/wlan_load_orig.sh
get 755 /data/hook/modules/repeater/udhcpc_repeater.sh     modules/repeater/udhcpc_repeater.sh
get 644 /data/hook/modules/repeater/mt7615_ap_patched.ko   modules/repeater/mt7615_ap_patched.ko

echo "=== tree ==="
ls -la /data /data/hook /data/hook/lib /data/hook/modules/repeater
echo INSTALL_DONE
