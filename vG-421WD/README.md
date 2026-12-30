# vG-421WD — cấu trúc thư mục

Cập nhật: 2026-12-30

Thiết bị: `192.168.2.254` (telnet `admin` / `<telnet-password>`). `/data` trên ONT này
tương đương `/usercfg` trên HV3601P: hook `/data/boot.sh` chạy mọi feature trong
`/data/features/*/apply.sh` lúc boot.

## Trạng thái

**ĐÃ TRIỂN KHAI THÀNH CÔNG (2026-12-19).** Đã lấy lại **~138 MB** NAND mount rw
mà không vá firmware, không ghi bootloader/kernel/rootfs, **không đụng bank B**.

| Mount | Thiết bị | Kích thước | Trống |
|---|---|---|---|
| `/data/storage` | `/data/devnodes/mtdblock13` (mtd13 runtime do module tạo) | 104 MB | ~102 MB |
| `/data/storage1` | `/dev/mtdblock10` (`ubifs`, trống sẵn) | 32 MB | ~31 MB |
| `/data/storage2` | `/dev/mtdblock8` (`opt0`, trống sẵn) | 8 MB | ~7,5 MB |

Module `mtdadd.ko` (tên `mtdadd9`) tự load qua `/data/features/30_storage/apply.sh`.
Chi tiết: `analysis/FREE_SPACE_ANALYSIS.md` (mục 5), `kernel-module/README.md`.

**TR-069/CWMP đã tắt (2026-12-30).** Feature `45_disable_tr69` đặt
`Cwmp_Entry Tr069Enable=0` qua `tcapi` và bind-mount `/dev/null` đè lên
`/userfs/bin/tr69`, chặn `checkTR69Process` trong `libcentral_ctrl_svc.so` tự
respawn tiến trình (~10 giây/lần). Không cần reboot; feature tự chạy lại mỗi lần
boot qua `/data/boot.sh`. Rollback: `umount /userfs/bin/tr69`, đặt lại
`Tr069Enable=1` (`tcapi set/commit/save`), rồi chạy `/userfs/bin/tr69 &`.

**Đã tắt dịch vụ không dùng (2026-12-30).** Feature `50_trim_unused` tắt
`tcpdump` DNS, nhóm PON/OMCI (`omci`, `ponmgr`, `check_status.sh`) và nhóm
Wi-Fi/Mesh (`svchost` wlan.svc/mesh.svc) do cổng quang và Wi-Fi đã hỏng; giữ
nguyên `ehvnbot`, cron DataNRO, LAN/WAN, DNS/DHCP, web UI, telnet. Các
binary/script/module (kể cả `mt7615_ap.ko`) bị bind-mount `/dev/null` để không
thể nạp lại, kèm keeper loop kiểm tra mỗi 10s/60s; giải phóng ~17–20 MB RSS.
**Không `rmmod mt7615_ap`**: đã thử và gây kernel panic (`Oops`, `SWREBOOT_BY_PANIC`)
làm router tự khởi động lại. Keeper ghi PID thật bằng `$!` (không dùng `$$`
trong subshell) nên rollback chỉ cần `kill $(cat /var/run/trim_unused.pid)`.
Rollback chi tiết: xem comment đầu file `features/50_trim_unused/apply.sh`.

## Cây thư mục

```
Z:\VMShare\Router\vG-421WD\
├─ analysis\                  Báo cáo phân tích
│  └─ FREE_SPACE_ANALYSIS.md  >>> phân tích dung lượng trống + phương án D (đã làm)
├─ backups\                   Dump NAND đầy đủ + bản đã patch + giải nén binwalk
│  ├─ 421wd_dump.bin          >>> dump stock 256 MB (KHÔNG XOÁ)
│  ├─ 421wd_dump_patched_noeos.bin   dump đã patch, bỏ marker EOS
│  ├─ 421wd_dump.bin.extracted\      squashfs/jffs2 đã giải nén từ dump
│  ├─ dump_ref_2C0000.bin     block tham chiếu vùng kernel
│  └─ dump_ref_80000.bin      block tham chiếu vùng bootloader
├─ firmware\                  Ảnh firmware / bank đã patch (artifact ghi flash)
│  ├─ bankA_eb140*.bin, bankA_eb144_restore.bin
│  ├─ bankB_eb153_*.bin
│  ├─ tclinux*.bin, tclinux_slave*.bin
│  ├─ boot_patched_rootfs_slave.bin
│  └─ eb0_fixed.bin
├─ patches\                   Mảnh vá nhỏ / flag dùng khi dựng ảnh
│  └─ fragA_*.bin, fragB_*.bin, flag0.bin
├─ scripts\                   Script rời (chạy trên router / tiện ích)
│  ├─ boot.sh                 boot hook dạng feature (bản cũ)
│  ├─ install_hook.sh         cài hook qua HTTP :8000/hook
│  ├─ payload.sh              giữ chỗ (đã thay bằng features)
│  └─ test_rep.sh             thử repeater/RT2860AP
├─ features\                  Feature tự chạy lúc boot (/data/features/)
│  ├─ 10_permanent_telnet\
│  ├─ 20_lan_network\
│  ├─ 35_time_sync\
│  ├─ 40_datanro\
│  ├─ 40_discord_bot\
│  ├─ 45_disable_tr69\        >>> tắt TR-069/CWMP (bind /dev/null + Tr069Enable=0)
│  └─ 50_trim_unused\         >>> tắt tcpdump DNS, PON/OMCI, Wi-Fi/Mesh không dùng
├─ hook\                      Bộ hook legacy, được serve tại http://...:8000/hook
│  └─ boot_delegate.sh, boot.sh, common.sh, modules\
├─ kernel-module\             Nguồn + build + deploy module mtdadd.ko
│  ├─ src\ (mtdadd.c), headers\, build\, tools\, deploy\
│  └─ README.md               >>> runbook build/deploy/rủi ro
├─ lan_client\                Script cấu hình LAN client / repeater
└─ unlock-421wd\              Repo gốc "unlock temp telnet" (git, extractions riêng)
   └─ README.md, README_EN.md, Assets\, extractions\
```

## Backup quan trọng (KHÔNG XOÁ)

| File | SHA-256 | Ghi chú |
|---|---|---|
| `backups\421wd_dump.bin` | `1aa46ba5d360ec84481920b33af8829c56c7cff7ad7bf87811dc9a553a1448f8` | Dump stock 256 MB, trước mọi can thiệp |
| `backups\421wd_dump_patched_noeos.bin` | `d947e5cb29994d10bda86b171c65e8d6ab2a4b20556ec2e23f19078f3d532133` | Dump đã patch, bỏ marker EOS |
| `kernel-module\src\mtdadd.c` | `fa5d1633d4ba43e44c23f4893a46976e495b95e9f45d4e4f9294a0dfcc867fe4` | Nguồn module tạo partition runtime |

## Lưu ý đường dẫn

- Không đổi tên thư mục `vG-421WD`: `kernel-module\README.md` có lệnh `cd` tuyệt đối
  tới `Z:\VMShare\Router\vG-421WD\kernel-module`, và `install_hook.sh` serve `hook\`
  từ gốc thư mục này (`http://192.168.111.3:8000/hook/...`).
- `scripts\*.sh` chủ yếu là script chạy **trên router** (`/data/...`), không phải đường
  dẫn trên PC, nên việc dời vào `scripts\` không ảnh hưởng thiết bị.
- Tham chiếu tới dump trong `analysis\FREE_SPACE_ANALYSIS.md` đã được cập nhật theo
  cấu trúc mới (`backups\421wd_dump.bin.extracted\...`).
- Các file trong `firmware\` / `patches\` là artifact của hướng vá firmware (A/B/C),
  **không còn dùng** trong phương án D đang chạy — giữ lại để rollback/tham khảo.
