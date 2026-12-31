# P3_kit — bộ triển khai cho HV3601P V9.2.0P3_VN1

Bộ này là bản **đã hiệu chỉnh cho firmware P3** (rootfs CRC `0xB090D9E3`).
Không dùng chung payload của `Router_final_HV3601P` (đó là bản P4, CRC `0x5B3F945D`).

## Khác P4 (điểm mấu chốt)

| Thành phần | P4 | P3 (bộ này) |
|---|---|---|
| Boot hook | `block129_cipher_crcneutral.bin` | `payload/p3_block129_patched.bin` (CRC-neutral, ino=492, ver=0x7FFFFFFF) |
| `/etc/inittab` | ino 491 | ino **492** |
| `mtd_idr` | `0xC06A6A68` | **`0xC06A69A8`** → `payload/mtd11_patch_p3.elf` |
| `globalenv_register.lua` | 13.030 B | **13.073 B** → `payload/globalenv_register_p3_patched.lua` |
| 50_wlansync | lưu/khôi phục `sync.conf` | **mặc định TẮT**, bỏ `sync.conf` |
| 60_repeater_bridge | bridge thuần (bật) | **TẮT** (`apply.sh.off`) — gây lỗi phân chia IP |
| 70_wisp | không có | **WiFi upstream → WAN, DHCP riêng 192.168.2.x** |

## Nội dung

```
payload/
  p3_block129_patched.bin          block129 đã vá hook (ghi vào 0x1A80000)
  bankA_blk129_orig.bin            bản gốc để khôi phục
  globalenv_register_p3_patched.lua  Lua đã vá cho P3
  globalenv_register_p3_orig.lua   Lua gốc P3
  mtd11_patch_p3.elf               ELF mở rộng other 2MB -> 44MB
  config_admin_admin.bin           config type 0: web + telnet admin/admin
usercfg/                           cây /usercfg đầy đủ (8 feature: 10_..80_, 60_ tắt; 70_wisp, 80_cloudflared)
tools/                             script sinh/triển khai (p3_*.py, tftp_server.py, make_mtd11_patch.py)
MANIFEST.sha256                    sha256 toàn bộ file
```

## Triển khai (tóm tắt)

1. Sao lưu: `tools/p3_backup_flash.py` (4 vùng 128 KB).
2. Kiểm tra payload: `tools/p3_build_patch.py --selftest` (kiểm chứng bằng bản P4 thật).
3. Chép script: tar `usercfg/` → đẩy qua TFTP/HTTP → giải nén vào `/usercfg`.
4. Ghi **chỉ bank A**: `tools/p3_flash_bankA.py --go` (dry-run trước).
5. Reboot: `tools/p3_reboot_verify.py` — phải thấy `currentverphyaddr = 0x00700000`;
   nếu nhảy sang `0x02500000` → khôi phục ngay (xem mục Rollback).
6. Feature `20_workmode` sẽ copy Lua P3 từ `usercfg/` → bind mount → restart httpd.
7. cloudflared: build `GOOS=linux GOARCH=arm GOARM=5 CGO_ENABLED=0` (bản mới nhất),
   nén UPX, đặt `/mnt/other/cloudflared.upx` (feature `80_` tự chạy).

## Cấu hình mạng hiện tại (WISP)

Router đang dùng WiFi **2.4GHz `VNPT CHI` / `<wifi-password>`** làm WAN, còn LAN là
mạng riêng `192.168.2.0/24` do chính router phát DHCP:

- `STAProfile` row 0 (card 1 / apcli0): `VNPT CHI`, `Valid=1`;
  `STAIF.SyncEnable=0` (do `50_wlansync` giữ, tránh cspd ghi đè SSID).
- `WanMode.ShowWorkMode=7` (repeater) chỉ để vendor giữ `apcli0` lên;
  **không dùng bridge** — `60_repeater_bridge` đã tắt.
- `apcli0` bị tách khỏi `br0`, IP tĩnh `192.168.1.200/24` (firmware không có
  DHCP client), default route qua `192.168.1.1`.
- `br0` = `192.168.2.253/24`, DHCP pool `192.168.2.1–252`, gateway/DNS
  `192.168.2.253`.
- NAT `MASQUERADE 192.168.2.0/24 -> apcli0`, `ip_forward=1`;
  dnsmasq upstream `192.168.1.1` + `8.8.8.8`.
- Đổi thông số tại `usercfg/features/70_wisp/wisp.conf` (không sửa script).
- Script: `tools/p3_setup_wisp.py` (set STAProfile), `p3_wisp_apply.py`
  (áp live), `p3_push_wisp.py` (đẩy feature), `p3_wisp_verify.py`.

### cloudflared

Token tunnel được lưu trong `usercfg/features/80_cloudflared/apply.sh`
(**không in ra log**). `apply.sh` ghi nameserver vào `/var/tmp/default_resolv.conf`
(bắt buộc vì `/etc/resolv.conf` là symlink tới file này trên tmpfs) rồi chạy
`cloudflared.upx tunnel --protocol http2 ... run`. Dùng `setsid` khi khởi động
thủ công từ telnet. Kiểm tra: `/proc/net/tcp` phải có vài connection tới cổng
`7844` (hex `1EA4`) do process `cloudflared.upx`.

Kiểm chứng sau reboot: `ip route` có `default via 192.168.1.1 dev apcli0`;
`từ PC` chạy `ping -S 192.168.2.1 8.8.8.8` và
`curl --interface 192.168.2.1 http://www.google.com` phải OK.

Chi tiết đầy đủ, hash và nhật ký: `../analysis/out/P3_DEPLOY_REPORT.md`.

## Rollback

```powershell
python tools\p3_flash_bankA.py --restore --go
python ..\Router_final_HV3601P\tools\flash_hook.py --host 192.168.22.253 --reboot
```

Không bao giờ ghi header, không ghi bank B. Nếu cần tắt từng feature: đổi
`apply.sh` → `apply.sh.off` trong `/usercfg/features/<ten>/`.
