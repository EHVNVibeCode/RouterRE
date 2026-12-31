/usercfg/features - moi chuc nang 1 thu muc con
================================================================
10_mtd11       : mo rong phan vung 'other' (mtd11) 2MB->44MB trong RAM + mount /mnt/other
20_workmode    : khoi phuc trang Work Mode (bind-mount globalenv_register da patch)
30_bandselect  : them muc "Band selection" vao trang Wireless Repeater
                 (overlay multiap_work_mode_menu.lua + file goc .orig.lua)
40_utf8ssid    : cho phep SSID UTF-8 (overlay common_lib.js, noi rule ASCII)
50_wlansync    : mac dinh TAT "Wireless Configuration Sync" moi lan vao repeater.
                 Khong luu / khoi phuc lua chon (bo /usercfg/sync.conf).
                 cspd ep STAIF.SyncEnable=1 luc vao repeater -> apply.sh ep ve 0.
                 Guard 300s: neu cspd ep tre lai 1 thi ep ve 0 lai.
                 Sau GRACE khong can thiep; nguoi dung co the bat tam thoi trong
                 web UI (lan sau vao repeater lai mac dinh tat).
                 Ap lai bang `sendcmd 1 wlan_mgr apcli 0` (khong reset wifi).
                 Chi chay khi dang o che do repeater.
60_repeater_bridge: DA VO HIET HOA (apply.sh -> apply.sh.off).
                [type bridge thuan, TAT DHCP server, apcli0 nam trong br0 -
                 chinh la nguyen nhan "loi phan chia IP". Khong dung cho cau
                 hinh hien tai. mode.sh VAN DUOC 50_wlansync dung.]
70_wisp        : Cau hinh dang dung: WiFi lam WAN + DHCP rieng 192.168.2.x.
                 - STAProfile1 (card 1 / 2.4GHz / apcli0) = "VNPT CHI" /
                   <wifi-password>, Valid=1; STAIF.SyncEnable=0 (50_wlansync giu).
                 - apcli0 KHONG nam trong br0; la WAN, IP tinh 192.168.1.200/24
                   (firmware khong co DHCP client), gateway 192.168.1.1.
                 - br0 = LAN 192.168.2.253/24; DHCP server BAT, pool
                   192.168.2.1-252, gateway/DNS = 192.168.2.253.
                 - NAT MASQUERADE 192.168.2.0/24 -> apcli0, ip_forward=1.
                 - DNS: /var/tmp/default_resolv_proxy.conf = 192.168.1.1 +
                   8.8.8.8; HUP dnsmasq.
                 - wisp.conf: sua WANIP/GW/DNS ma khong can sua script.
                 - apply.sh (boot) doi apcli0 associate (co the wlansetall)
                   roi ap cau hinh + khoi dong watchdog 15s.
                 - watchdog tu sua khi vendor dua apcli0 vao lai br0 / xoa
                   route / tat DHCP.
                 - Hien tai WanMode.ShowWorkMode=7 (repeater) de vendor giu
                   apcli0 len; phan routing do feature nay lam.
80_cloudflared : cai/check cloudflared (binary /mnt/other/cloudflared.upx).

Moi thu muc co apply.sh. /usercfg/boot.sh goi lan luot cac apply.sh
theo thu tu ten thu muc, sau do restart httpd mot lan.

Tat ca deu la bind-mount RAM, khong ghi vao rootfs.
Muon tat 1 chuc nang: doi ten apply.sh (vd apply.sh.off) hoac xoa thu muc.
Cau hinh WiFi upstream nam trong DB (/usercfg/db_user_cfg.xml) qua sendcmd
`STAProfile` - khong ghi trong feature.
