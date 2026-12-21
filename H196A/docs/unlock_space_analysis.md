# H196A — phân tích dump flash & phương án mở khoá chỗ trống

Ngày 2026-11-21. Nguồn:
- `backups/firmware/H196A_V9_V9.0.0P1N6_MESHADCA_CLOUD.BIN` (138,412,032 B = **128 MB main + 4 MB OOB**,
  đã tách OOB thành `backups/firmware/H196A_P1N6_main128.bin`)
- `backups/firmware/H196A_c18_full_128m_flash.bin` (134,217,728 B = 128 MB, U-Boot header 96 MB)
- `backups/firmware/H196A_UBOOT_c18_unlocked.bin` (1 MB, U-Boot đã patch)
- Thăm dò trực tiếp router `192.168.33.1` (root telnet)

---

## 1. Dump cho thấy gì

### 1.1 Bản đồ flash 128 MB (ảnh sạch P1N6_MESH)

```
0x00000000..0x00080000   Bootloader (U-Boot), header "128s" size=0x08000000 (128M)
0x000C0000..0x000E0000   (một phần bootloader / env)
0x00100000..0x00110000   tag   (seri ZTEEH7VN7615478, model H196A_A03C, V9.0.0)
0x00200000..0x00230000   wifi / USB data
0x00300000..0x00500000   usercfg + defcfg (2 MB + 2 MB)  [theo firmware c18]
0x004C0000..0x00620000   phần config/rootfs nhỏ
0x00700000..0x017F0000   firmware A: kernel1 uImage + rootfs JFFS2 + version header @0x17E0010
0x02000000..0x030F0000   firmware B: kernel2 uImage + rootfs JFFS2 + version header @0x30E0010
0x03100000..0x07FFFFFF   TOÀN FF — ~79 MB trống, KHÔNG có partition nào trỏ tới
```

### 1.2 So sánh 2 firmware

| | c18 (dump cũ) | P1N6_MESH (dump mới) |
|---|---|---|
| U-Boot header size | `0x06000000` (**96 MB**) | `0x08000000` (**128 MB**) |
| Firmware A | 0x700000..0x1990000 | 0x700000..0x17F0000 |
| Firmware B | 0x2000000..0x3290000 | 0x2000000..0x30F0000 |
| Version string | `V9.0.0C18_VN1` | `V9.0.0P1N6_MESH` |

=> Dù U-Boot c18 khai 96 MB, **kernel đã thấy full 128 MB** (`mtd0 = 0x08000000`).
Vấn đề không phải kích thước flash, mà là **bảng phân vùng chỉ định nghĩa tới ~0x2320000**.

**RAM:** H196A có **128 MB RAM vật lý** (`/proc/iomem`: System RAM = `0x40000000..0x47ffffff`),
cmdline `mem=128M`. MemTotal ~103956 kB, MemAvailable chỉ ~40 MB (đo lúc này: Slab 27 MB,
trong đó SUnreclaim 15.5 MB; AnonPages 10 MB). HV3601P có `mem=256M` (gấp đôi) nên mới
có ~120 MB trống — **không phải H196A bị cắt RAM do bootargs**. Không thể tăng RAM bằng
cách đổi `mem=` vì phần cứng chỉ có 128 MB.

### 1.3 U-Boot đã có sẵn khái niệm "other"

Trong U-Boot (offset ~0x568xx) có chuỗi:
```
read other failed! / erase other failed! / write other failed!
boot kernel <name> - kernel name: kernel1 / rootfs / rootfs1 / other / all
mtdpart=%d, offset=0x%x, mtdpartoffset=0x%x, mtdPartsize=0x%x, length=0x%x
pdt_start_kernel [...]
```
=> **U-Boot hỗ trợ đọc/ghi/xoá một partition tên `other`**, giống hệt cơ chế HV3601P.
Chỉ là firmware H196A hiện tại không khai báo `other` trong bảng phân vùng.

---

## 2. Patch trong `UBOOT_c18_unlocked.bin` (chỉ 41 byte)

| Vị trí | Thay đổi | Ý nghĩa |
|---|---|---|
| `0x202D4..0x202F3` | 32 byte hash (SHA256-like) | cập nhật checksum sau khi sửa code |
| `0x5DED4..0x5DEDC` | 3 con trỏ hàm trong bảng dispatch | đổi từ `0x47F1D750/54/5C` (vùng **toàn số 0** = callback bị vô hiệu hoá) sang `0x47F02140/54/6C` (các hàm NAND đã có sẵn trong U-Boot) |

Giải mã 3 hàm đích (load base U-Boot = 0x47F00000):
- `0x47F02140` — nhánh retry/timeout trong hàm chờ NAND ready (đọc status register `0xD00000+0x410`, mask `0x2008`)
- `0x47F02154` — `mov r0,#0; return` (báo thành công)
- `0x47F0216C` — hàm đọc/ghi NAND phức tạp (đọc status `0xD00000+0x180`, gọi helper, xử lý bad block)

**Kết luận:** bản "unlocked" **kích hoạt lại 3 callback NAND bị tắt** (đặt con trỏ về NULL trong bản stock) và cập nhật hash. Đây chính là cơ chế cho phép U-Boot thao tác với vùng flash ngoài bảng phân vùng mặc định — **có thể flash trực tiếp lên mtd1** (cần backup trước).

---

## 3. Các phương án mở khoá chỗ trống (xếp theo độ khả thi)

### A. Flash thô + boot-loader tự viết — **KHẢ THI NGAY, rủi ro thấp nhất**
- Ghi binary cloudflared (bản UPX 5.8 MB) vào vùng `0x03100000..0x07FFFFFF` qua `/dev/mtd0` (root có quyền ghi).
- Thêm boot hook trong `/etc/inittab` (đã chứng minh khả thi ở báo cáo trước).
- Lúc boot, một ELF ARM nhỏ (kỹ thuật `make_mtd_writer.py` của HV3601P) đọc từ `/dev/mtd0` offset đã chọn và chép ra `/tmp`, rồi chạy.
- **Ưu:** không cần sửa U-Boot/kernel/partition table; dùng được ~79 MB.
- **Nhược:** `/tmp` là tmpfs → tốn RAM; RAM trống chỉ ~49 MB → vẫn cần test RSS thực tế. Binary nằm ở vùng "vô chủ" (không có filesystem) → phải tự quản lý.

### B. Patch `mtd_info` trong RAM qua `/dev/mem` — **khá khả thi, rủi ro trung bình**
- Kỹ thuật y hệt HV3601P: tìm `mtd_idr` trong BSS kernel → lấy `mtd_info` → sửa `size`/`offset`.
- Ở H196A không có mtd11 để sửa `size`, **nhưng có thể đổi `mtd_info` của mtd4 (usercfg)**:
  - lúc boot: copy nội dung `/usercfg` ra `/tmp` → umount → patch offset=0x03100000, size=~44 MB → mount lại `/dev/mtdblock4` → copy dữ liệu về.
  - Kết quả: `/usercfg` trở thành phân vùng rw ~44 MB bền qua reboot (dữ liệu nằm ngoài vùng gốc, vẫn còn sau reboot).
- Cần dò lại địa chỉ `mtd_idr` cho kernel H196A (khác HV3601P, nhưng `/proc/iomem` cho kernel data tới `0x40772A6B` → BSS ngay sau đó, dò Being `add_mtd_device`/`idr_find`).
- **Ưu:** có filesystem jffs2 thật, binary chạy trực tiếp (page cache reclaim được → nhẹ RAM hơn tmpfs).
- **Nhược:** phải viết ELF ARM dò cấu trúc; cần validate cẩn thận các field (`erasesize=0x20000`, `writesize=0x800`, `index=4`).

### C. Flash U-Boot unlocked + dùng lệnh `other` — **khả thi nhưng nhiều bước**
1. Backup mtd1, flash `UBOOT_c18_unlocked.bin` (41-byte patch, đã hiểu rõ).
2. Dùng U-Boot (hoặc `fw_flashing`) ghi ảnh JFFS2 chứa cloudflared vào vùng `other` ở 0x03100000+.
3. Vẫn phải patch kernel/driver để kernel nhận diện phân vùng đó (xem B hoặc D).
- **Ưu:** tận dụng cơ chế có sẵn của nhà sản xuất.
- **Nhược:** sửa bootloader → rủi ro brick cao nhất; vẫn chưa giải quyết xong phần kernel.

### D. Patch bảng phân vùng trong kernel image — **kỹ thuật nhất, rủi ro cao**
- Bảng phân vùng là dữ liệu hardcode trong driver (`phy_partition`), **không phải DTB** (DTB ở 0x9F7BA0 chỉ có IRQ/clock/spi).
- Có thể sửa ảnh kernel (uImage uncompressed, load 0x40008000) trong mtd6/mtd7 để thêm entry trỏ tới 0x03100000.
- **Ưu:** giải pháp "sạch" nhất về mặt hệ điều hành.
- **Nhược:** phải reverse-engineer cấu trúc `phy_partition`; sửa kernel + version header có thể bị U-Boot từ chối (`curversignsize=0` nhưng vẫn có CRC/header); cần giữ bank kia làm fallback.

---

## 4. Khuyến nghị

1. **Làm A trước** để chứng minh được chỗ trống dùng được: ghi 1 file nhỏ vào 0x03100000 qua `/dev/mtd0`, đọc lại, reboot, đọc lại → xác nhận bền.
2. **Test RAM** với cloudflared UPX (chạy trực tiếp từ `/tmp`, không ghi flash) để đo RSS thực tế. Nếu RSS < ~40 MB và ổn định → A đủ dùng.
3. Nếu muốn filesystem bền/thân thiện hơn → làm **B** (patch `mtd_info` mtd4), tận dụng kinh nghiệm HV3601P.
4. **C/D chỉ khi thật sự cần** và đã có backup đầy đủ (mtd1 + cả 2 bank firmware).

## 5. Dữ liệu đã lưu

- `backups/firmware/H196A_P1N6_main128.bin` — ảnh flash 128 MB sạch (đã tách OOB)
- `backups/firmware/H196A_P1N6_oob4m.bin` — 4 MB OOB
- `deinterleave_nand.py`, `map_clean.py`, `analyze_kernel_dts.py`, `examine_dtb.py`, `parse_dtb.py`, `find_dtb_hash.py`, `find_partition_table.py`, `disasm_targets.py`, `disasm_uboot_patch.py`, `analyze_dumps.py`, `map_flash_regions.py`
- `dtb_9f7ba0.dtb`, `dtb_22f7ba0.dtb`

**Chưa flash/chạy bất cứ thứ gì trên router.** Mọi thao tác ghi đều cần xác nhận trước.
