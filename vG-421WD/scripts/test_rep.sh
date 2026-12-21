#!/bin/sh
# THỬ: copy .dat ra /data, sửa bản copy, mount -o bind đè lên path hệ thống
LOG=/tmp/test_rep.log
DAT=/etc/Wireless/RT2860AP/RT2860AP.dat
CP=/data/test_rt2860.dat
: > $LOG

echo "=== bind verify ===" >> $LOG
echo "BIND_MARKER=1" >> "$CP"
grep -c BIND_MARKER "$DAT" >> $LOG 2>&1
mount 2>&1 | grep -E 'test_rt2860|RT2860AP' >> $LOG

echo "=== copy pristine + patch ===" >> $LOG
# lấy bản gốc từ squashfs (chưa bind) để có file sạch
cp /usr/etc/Wireless/RT2860AP/RT2860AP.dat "$CP" 2>/dev/null || cp "$DAT" "$CP"
# bỏ marker nếu copy từ bản đã sửa
sed -i '/BIND_MARKER/d' "$CP"
setcfg() { sed -i "s|^$1=.*|$1=$2|" "$CP"; }
setcfg ApCliEnable 1
setcfg ApCliSsid "Cậu Thường"
setcfg ApCliAuthMode WPA2PSK
setcfg ApCliEncrypType AES
setcfg ApCliWPAPSK <wifi-password>
setcfg ApCliDefaultKeyID 0
grep -E '^ApCli' "$CP" >> $LOG

echo "=== apcli up ===" >> $LOG
ifconfig apcli0 down >> $LOG 2>&1
sleep 1
ifconfig apcli0 up >> $LOG 2>&1
sleep 12
echo "=== iwconfig ===" >> $LOG
iwconfig apcli0 2>&1 | grep -v Warning >> $LOG
echo "=== ifconfig ===" >> $LOG
ifconfig apcli0 >> $LOG
echo "=== survey ===" >> $LOG
iwpriv apcli0 get_site_survey 2>&1 | head -20 >> $LOG
echo DONE >> $LOG
