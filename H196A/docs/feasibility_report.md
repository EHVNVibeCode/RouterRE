# H196A — đánh giá khả năng tiêm script khởi động & chứa cloudflared

Ngày: 2026-11-21. Dữ liệu: thăm dò telnet trực tiếp `192.168.33.1` (root)
+ phân tích tĩnh firmware trong `Upgrade Brazill/`. **Chưa ghi flash, chưa cài/chạy cloudflared.**

## 1. Đặc tả thực tế

| Mục | H196A | HV3601P (tham chiếu) |
|---|---|---|
| SoC | ZTE ZX279128S, ARMv7 rev1, 2×Cortex-A9 | cùng |
| CPU flags | `half fastmult edsp tls` — **không VFP/NEON** | cùng → dùng được binary `GOARM=5` |
| Kernel | 4.1.25, `mem=128M` | 4.1.25 |
| RAM | MemTotal 103956 kB, **MemAvailable ~40–49 MB** | `mem=256M` (gấp đôi), ~120 MB trống |
| RAM vật lý | `/proc/iomem`: `0x40000000..0x47ffffff` = **128 MB** (cố định phần cứng) | 256 MB |
| rootfs | `/dev/mtdblock8`, jffs2 **ro**, 15.25 MB (0xF40000), offset 0xA20000 | 15.25 MB |
| Phân vùng rw | `usercfg` mtd4 2 MB (rảnh **1.5 MB**), `defcfg` mtd5 2 MB (rảnh 1.6 MB) | có thêm `other` mtd11 |
| tmpfs | `/tmp` 20 MB, `/var` 30 MB, `/mnt` 16 KB | `/tmp` 20 MB |
| Chữ ký firmware | `curversignsize = 0x00000000` | có cơ chế ngoài CRC |
| `/dev/mtd9` | chỉ là node tĩnh, `ENXIO` — **không có phân vùng `other`** | có mtd11 "other" |
| Flash trống | ~71 MB ở `0x03900000..0x08000000` (FF), không có filesystem nào map tới | mtd11 được expand lên 44 MB |

Bản đồ flash (từ sysfs `offset`):
```
mtd1 Bootloader 0x00000000 1M | mtd2 tag 0x00100000 1M | mtd3 wifi 0x00200000 1M
mtd4 usercfg    0x00300000 2M | mtd5 defcfg 0x00500000 2M
mtd6 kernel1    0x00700000 3.2M
mtd8 rootfs     0x00A20000 15.25M -> hết ở 0x01960000 (= curverheaderaddr)
mtd7 kernel2    0x02000000 3.2M -> hết 0x02320000
trống           0x03900000 .. 0x08000000 (~71 MB)
```
`/dev/mtd8` là **view đã giải mã** bởi `patch.ko` (dữ liệu thô tại 0xA20000 trên `/dev/mtd0`
không phải JFFS2 plaintext). Version header tại 0x1960000 là plaintext và khớp header
của `upgrade.bin`.

## 2. Câu hỏi 1 — Tiêm script khởi động? **CÓ, khả thi**

Chuỗi boot: `/etc/inittab` (`::sysinit:/etc/rc`) → `/etc/rc` → `/etc/init.norm`
(toàn bộ nằm trong rootfs **chỉ đọc**). Không có hook sẵn tới `/usercfg`, nhưng:

- Có root telnet → đọc/ghi được `/dev/mtd8`.
- rootfs là JFFS2 plaintext (qua view giải mã), node JFFS2 có CRC có thể tính lại.
- `curversignsize = 0` → không có chữ ký phải đối phó (khác HV3601P).

=> Có thể vá CRC-neutral node chứa `/etc/inittab` (hoặc `/etc/rc`) để thêm
`::once:/bin/sh /usercfg/boot.sh`, rồi đặt `boot.sh` trên `/usercfg` (jffs2 rw).
Cơ chế giống hệt HV3601P, thậm chí ít rào cản hơn (không cần giữ CRC header/signature).

**Điểm cần validate trước khi làm thật:** xác nhận ghi qua `/dev/mtd8` được
`patch.ko` mã hóa lại đúng (đọc lại sau khi ghi + reboot thử), và giữ nguyên
bank firmware còn lại làm fallback.

## 3. Câu hỏi 2 — Đủ chỗ chứa cloudflared "giống HV3601P"? **KHÔNG trực tiếp**

| Nhu cầu cloudflared (HV3601P) | Kích thước | H196A đáp ứng? |
|---|---|---|
| Binary thường | 24.6 MB | không (writable flash lớn nhất chỉ 1.6 MB trống) |
| `tar.gz` | 9.0 MB | không |
| UPX | 5.8 MB | **không** (1.5 MB + 1.6 MB = 3.1 MB < 5.8 MB) |
| Chạy từ `/tmp` | cần 20 MB tmpfs | có chỗ, **nhưng RAM chỉ còn ~49 MB** |

Khác biệt quyết định: H196A **không có phân vùng `other` (mtd11)**. Cách HV3601P
dùng ELF sửa `mtd_info.size` của mtd11 2 MB → 44 MB qua `/dev/mem` **không áp dụng**
(vì không có mtd11 để sửa size).

Có ~71 MB flash trống thật (0x3900000+), nhưng không có partition/filesystem nào
trỏ tới đó; `/dev/mtd9`, `/dev/mtdblock9` chỉ là node tĩnh (`ENXIO`).

### Các phương án khả thi (xếp theo độ dễ)

1. **Flash trống + loader tự viết (khả thi nhất).** Ghi binary UPX 5.8 MB vào
   vùng 0x3900000 qua `/dev/mtd0`; lúc boot, hook script chạy một ELF ARM nhỏ
   (kỹ thuật `make_mtd_writer.py` của HV3601P) đọc từ mtd0 và chép ra `/tmp`,
   rồi chạy. Nhược: vẫn tốn RAM; /tmp là tmpfs (không reclaim được).
2. **Tạo phân vùng ảo bằng `/dev/mem` (khó hơn nhiều).** Phải sửa bảng phân vùng
  /kernel để đăng ký mtd9 — HV3601P chỉ sửa `size` của partition có sẵn, H196A
   thì không có. Rủi ro cao.
3. **Dùng `/var` thay `/tmp`** để chứa binary (30 MB) — cùng nhược điểm RAM.

### RAM là nút thắt thực sự

HV3601P có ~120 MB trống và cloudflared tiêu 40–70 MB RSS → thoải mái.
H196A chỉ còn **~49 MB**; cộng thêm 5.8 MB (UPX) hoặc 24.6 MB (binary thường)
chiếm tmpfs → **rất sát ngưỡng / khả năng OOM cao**, đặc biệt lúc UPX giải nén
(cần ~24 MB tạm). Dù giải quyết được chỗ trên flash, độ ổn định vẫn kém hơn hẳn.

## 4. Kết luận

- **Tiêm script khởi động: CÓ** ( vá rootfs /etc/inittab, cơ chế như HV3601P ).
- **Chứa cloudflared giống HV3601P: KHÔNG ngay được.** Thiếu phân vùng `other`,
  writable flash chỉ ~3.1 MB, RAM trống ~49 MB so với ~120 MB. Có thể làm được
  bằng cách lưu binary vào vùng flash trống 71 MB + loader tự viết, nhưng đây là
  công việc đáng kể và **RAM vẫn là rủi ro chính**.
- Khuyến nghị: nếu mục tiêu là tunnel ổn định, cân nhắc chạy cloudflared trên
  thiết bị khác (HV3601P hoặc host LAN) thay vì ép lên H196A; hoặc先用 bản UPX
  test thực tế đo RSS trước khi quyết định đầu tư port.

Chưa thực hiện thay đổi nào trên router.
