# HV3601P V9.2 — bộ triển khai repeater (bản final)

Bộ tối giản để **mang sang một router HV3601P V9.2 khác** (cùng firmware
`V9.2.0P4_VN1`) và chạy ngay. Không chứa tài liệu phân tích, dump hay mã nguồn
nghiên cứu — những thứ đó nằm ở workspace `Z:\VMShare\Router`.

Bộ này làm 2 việc:

1. **Chèn hook boot** vào rootfs (vá 1 erase block 128 KB, CRC-neutral) để
   `/etc/inittab` có dòng `::once:/bin/sh /usercfg/boot.sh`.
2. **Chép cây `/usercfg`** (boot.sh + `features/*`) lên phân vùng rw mtd4.

Sau đó mỗi lần boot, `boot.sh` chờ hệ thống ổn định rồi gọi lần lượt
`features/*/apply.sh`, cuối cùng restart httpd một lần. Toàn bộ thay đổi chức
năng là **bind-mount trong RAM**, không sửa nội dung rootfs; chỉ `/usercfg`
(jffs2, rw) là bền qua reboot.

---

## 1. Yêu cầu

* Router HV3601P V9.2, firmware **V9.2.0P4_VN1** (version header + rootfs CRC
  `0x5B3F945D`; script tự kiểm tra và từ chối nếu khác).
* Telnet vào được shell root, mặc định `admin/admin` (bật trong web UI nếu tắt).
* Máy tính có **Python 3** (chỉ thư viện chuẩn).

---

## 2. Quick start

```powershell
cd Z:\VMShare\Router_final\tools

# (1) Kiểm tra (dry-run): bank, version, CRC, block 129, danh sách file /usercfg
python flash_hook.py --host 192.168.22.253 --check-fallback

# (2) Ghi hook + chép /usercfg
python flash_hook.py --host 192.168.22.253 --check-fallback --go

# (3) Reboot và kiểm tra
python flash_hook.py --host 192.168.22.253 --reboot
```

Mặc định là **dry-run**; chỉ `--go` mới ghi flash. Sau khi reboot, chờ ~90 s
để `boot.sh` chạy xong các feature (script chờ uptime ≥ 60 s).

Nếu router **đã có hook** và chỉ cần cập nhật feature:

```powershell
python push_usercfg.py --host 192.168.22.253
```

---

## 3. Kiểm tra trạng thái

```powershell
python verify_state.py --host 192.168.22.253
```

Các mốc cần đúng:

```
cat /etc/inittab            -> ::once:/bin/sh /usercfg/boot.sh
grep other /proc/mtd        -> mtd11: 02c00000 00020000 "other"
df -k /mnt/other            -> 45056 KB
mount | grep usercfg        -> 3 bind mount (globalenv_register, multiap_work_mode_menu, common_lib)
pgrep -f watchdog.sh        -> có PID
ip route                    -> default via <gw upstream> dev br0
cat /usercfg/boot.log       -> BEGIN/END rc=0 cho từng feature
```

---

## 4. Các feature

| Thư mục | Chức năng |
|---|---|
| `10_mtd11` | Mở rộng `other` (mtd11) 2 MB → 44 MB **trong RAM**, mount `/mnt/other`. Reboot trở về 2 MB, dữ liệu vẫn còn trên flash. |
| `20_workmode` | Bind-mount `globalenv_register.lua` đã vá → trang **Work Mode** hoạt động. |
| `30_bandselect` | Bind-mount `multiap_work_mode_menu.lua` → thêm mục **Band selection** trong trang Wireless Repeater. |
| `40_utf8ssid` | Bind-mount `common_lib.js` → cho phép **SSID UTF-8**. |
| `50_wlansync` | Mặc định **TẮT** Wireless Configuration Sync mỗi lần vào repeater (không lưu trạng thái; cspd ép 1 thì ép về 0 trong 300s). |
| `60_repeater_bridge` | **Đã tắt** (`apply.sh.off`) — bridge thuần làm mất DHCP riêng, gây lỗi phân chia IP. Giữ `mode.sh` cho `50_wlansync`. |
| `70_wisp` | Cấu hình đang dùng: `apcli0` (WiFi 2.4GHz `VNPT CHI`) = WAN qua NAT, `br0` = LAN `192.168.2.0/24` do router phát DHCP. Đọc `features/70_wisp/wisp.conf` để đổi WANIP/gateway/DNS. |
| `80_cloudflared` | Cloudflare Tunnel (`cloudflared.upx` trong `/mnt/other`), tự chờ mạng + đồng bộ giờ rồi chạy tunnel. Token và `cacert.pem` nằm trong `features/80_cloudflared/`. |

Chỉ **50_wlansync** phụ thuộc chế độ (chỉ áp khi `WanMode.ShowWorkMode` trỏ
tới row `WorkMode="repeater"`). `70_wisp` chạy mọi lúc: chờ `apcli0` associate
rồi tách khỏi `br0`, gán IP WAN, DEFAULT route, NAT, DNS; watchdog 15s tự sửa
khi vendor ghi đè.

Chi tiết từng feature: `/usercfg/features/README.txt` (được chép kèm).

---

## 5. Hành vi khi ở chế độ repeater

* `apcli0` được thêm vào `br0` → LAN/WiFi thông minh với upstream ở lớp 2.
* **DHCP server nội bộ TẮT**; client LAN xin lease trực tiếp từ router upstream
  (nhận gateway + DNS của upstream, không NAT).
* `arp_stolen = 0` (HV3601P mặc định 3 = chặn ARP LAN↔WAN).
* **Không giả định upstream là `192.168.2.0/24`.** Tự dò gateway:
  cấu hình đã lưu → bảng neighbor (ARP) → quét gateway phổ biến
  (`192.168.x.1/.254`, `10.x`, `172.16.x`) → quét toàn bộ `/24` của vài subnet
  phổ biến. Ưu tiên gateway có MAC trùng BSSID của AP đang kết nối, rồi chọn IP
  còn trống trong subnet đó.
* Mất kết nối / đổi router / đổi subnet → watchdog 20 s dò lại (ARP gateway thất
  bại 2 lần liên tiếp).
* **Không hardcode DNS**: đọc lần lượt `DNSSettings` → `DHCP4sPool` →
  `IPv4Address` → `IPInterface.OverridedDNS`, cuối cùng mới dùng gateway.
* Ghi `/var/tmp/{default_resolv.conf,resolv.conf,wancid_realname_map.conf}`
  bằng **TAB** (resolver `csp_gethostbynameMix` của ZTE bắt buộc TAB) và đặt
  `default via <gw> dev br0` trong `table.DEV.IP.IF1` để trang quản trị ping được.
* `192.168.22.253/24` trên `br0` là đường quản trị dự phòng. Nếu upstream cũng
  dùng `192.168.22.x` và `.253` bị chiếm, LAN tự đổi sang `192.168.123.253`
  (trả về khi thoát repeater).

---

## 6. Trạng thái lưu trên router

| Đường dẫn | Nội dung |
|---|---|
| `/usercfg/boot.log` | log của hook và từng `apply.sh` |
| `/usercfg/repeater.conf` | `GW=`, `NET=`, `IP=` đã dò được |
| `/var/tmp/repeater.*` | ip/dns/pid/lock (mất khi reboot) |
| `/var/tmp/wlansync.*` | seen/mode/ts/guard (mất khi reboot) |

---

## 7. Rollback

Gỡ hook boot (trả block 129 gốc cho bank đang boot):

```powershell
python flash_hook.py --host 192.168.22.253 --restore --go
python flash_hook.py --host 192.168.22.253 --restore --go --reboot
```

Tắt một feature mà không gỡ hook: đổi tên `apply.sh` → `apply.sh.off` trong
`/usercfg/features/<ten>/` rồi reboot (hoặc xoá thư mục).

Header gốc 2 bank có trong `payload/hdrblockA_full.bin` / `hdrblockB_full.bin`
(mỗi file 128 KB) — chỉ dùng khi thao tác tay; luồng bình thường **không bao
giờ ghi header**.

---

## 8. Cảnh báo

* **Không sửa `bootargs`/Bootloader, không sửa version header.** U-Boot sẽ từ
  chối bank và fallback.
* Giữ **bank còn lại nguyên gốc** làm fallback (`--check-fallback` để xác nhận).
* `/dev/mtd8` là view đã giải mã; muốn đọc/ghi ciphertext phải qua `/dev/mtd0`.
* Mở rộng `other` chỉ là thay đổi **runtime trong RAM**; đừng ghi trực tiếp
  `/dev/mtdblock11` quá 2 MB khi hook chưa chạy.
* Không dùng `sendcmd` để chuyển chế độ work mode — chuyển trong web UI.

---

## 9. Nội dung thư mục

```
Router_final\
├─ README.md                        file này
├─ MANIFEST.sha256                  sha256 toàn bộ file
├─ payload\
│  ├─ block129_cipher_crcneutral.bin   bản vá hook (dùng khi --go)
│  ├─ block129_cipher_orig.bin         bản gốc (dùng khi --restore)
│  ├─ hdrblockA_full.bin               header block A gốc (dự phòng)
│  └─ hdrblockB_full.bin               header block B gốc (dự phòng)
├─ usercfg\                         cây chép lên /usercfg
│  ├─ boot.sh
│  └─ features\
│     ├─ README.txt                 mô tả chi tiết từng feature
│     ├─ 10_mtd11\        apply.sh + mtd11_patch.elf
│     ├─ 20_workmode\     apply.sh + globalenv_register_patched.lua
│     ├─ 30_bandselect\   apply.sh + multiap_work_mode_menu.lua (.orig.lua)
│     ├─ 40_utf8ssid\     apply.sh + common_lib.js
│     ├─ 50_wlansync\     apply.sh
│     ├─ 60_repeater_bridge\ apply.sh.off + mode.sh + watchdog.sh
│     ├─ 70_wisp\         common.sh + apply.sh + watchdog.sh + wisp.conf
│     └─ 80_cloudflared\ apply.sh + cacert.pem
└─ tools\
   ├─ flash_hook.py       cài hook boot + chép /usercfg (mặc định dry-run)
   ├─ push_usercfg.py     chỉ chép /usercfg (router đã có hook)
   ├─ verify_state.py     kiểm tra trạng thái sau boot
   ├─ tnclient.py         telnet client
   └─ make_mtd_writer.py  sinh ELF ARM32 ghi/erase MTD (flash_hook dùng)
```
