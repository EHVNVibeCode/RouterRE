# vG-421WD — Phân tích dung lượng trống SPI NAND 256MB

Ngày: 2026-12-19. Thiết bị: `192.168.2.254` (telnet `admin` / `<telnet-password>`, đã có hook `/data/boot.sh` + `/data/features/*`).

## 1. Kết luận ngắn

| Câu hỏi | Kết luận |
|---|---|
| Còn nhiều chỗ trống không? | **Rất nhiều**: ~191,6 MB / 256 MB là `FF` (chỉ ~64,4 MB có dữ liệu). |
| Đã expose thành phân vùng chưa? | **Một phần**: `ubifs` (mtd10, 32 MB) và `opt0` (mtd8, 8 MB) đã là partition nhưng để trống, chưa mount. Vùng lớn ~111 MB ở cuối **không có partition nào** (ngoài `reservearea` 2,25 MB). |
| Lấy lại được như 2 router ZTE? | **Có.** Dễ hơn HV3601P (không mã hoá AES). Mức 40 MB làm ngay qua mount JFFS2; mức ~111 MB cần vá chuỗi `mtdparts` trong kernel (tương tự CRC-neutral patch của ZTE). |

## 2. Bằng chứng

### 2.1 Bảng phân vùng (telnet)

```
dev:    size   erasesize  name
mtd0: 00040000 00020000 "bootloader"    256 KB
mtd1: 00040000 00020000 "romfile"       256 KB
mtd2: 00240089 00020000 "kernel"        ~2,25 MB  (sub của tclinux)
mtd3: 00f90000 00020000 "rootfs"        ~15,6 MB  (sub của tclinux)
mtd4: 01900000 00020000 "tclinux"       25 MB
mtd5: 00240f75 00020000 "kernel_slave"  ~2,25 MB
mtd6: 01170000 00020000 "rootfs_slave"  ~17,4 MB
mtd7: 01900000 00020000 "tclinux_slave" 25 MB
mtd8: 00800000 00020000 "opt0"          8 MB
mtd9: 01000000 00020000 "opt1"          16 MB  -> mount rw tại /data
mtd10:02000000 00020000 "ubifs"         32 MB  -> trống, chưa mount
mtd11:00200000 00020000 "config"        2 MB
mtd12:00240000 00020000 "reservearea"   2,25 MB
```

Mount: `/dev/mtdblock3 on / squashfs(ro)`, `/dev/mtdblock9 on /data jffs2(rw)`, `/dev/mtdblock11 on /usr/config/WLan/MAP jffs2(rw)`.
`df -k`: `/data` = 16384 KB, đã dùng 5672 KB, **còn 10712 KB (~10,7 MB)**.

### 2.2 Kernel `mtdparts` (giải nén kernel tại `backups/421wd_dump.bin.extracted/10000/decompressed.bin`, offset `0x2C958`)

```
25m[tclinux],25m[tclinux_slave],8m[opt0],16m[opt1],32m[ubifs],2m[config]
```
cộng 2 partition 256K đầu (`bootloader`, `romfile`) và `reservearea` 2,25 MB do kernel tự thêm. Tổng vùng có partition = **~110,75 MB (0x0–0x6EC0000)**. Phần **0x6EC0000–0x10000000 (~145,25 MB) không nằm trong partition nào**.

### 2.3 Bản đồ dump `backups/421wd_dump.bin` (268.435.456 B, quét theo block 128 KB)

```
0x00000000-0x02D40000   45,25 MB  USED  (bootloader + 2 bank firmware)
0x02D40000-0x03A80000   13,25 MB  FF    (đuôi bank slave 5,25M + opt0 8M)
0x03A80000-0x04A80000   16,00 MB  USED  (opt1 = /data, JFFS2)
0x04A80000-0x06A80000   32,00 MB  FF    (= ubifs/mtd10, hoàn toàn trống)
0x06A80000-0x06C80000    2,00 MB  USED  (config/mtd11)
0x06C80000-0x0DE00000  113,50 MB  FF    (reservearea 2,25M + ~111,25M không partition)
0x0DE00000-0x10000000   34,00 MB  FF chủ yếu, có vài block dùng:
      0xDE40000 / 0xDE80000 : 2 bản ctromfile.cfg nén (dự phòng hãng)
      0xDF00000 : marker "12344321"
      0xEBA0000 : marker "RAWB"
      0xFFE00000 : block cuối chip
```

Tổng: **FF = 1533 block = 191,62 MB**, USED = 515 block = 64,38 MB.

Khớp chéo: `fstab` của firmware có `/dev/mtdblock9 /data jffs2`, và `usr/script/mount_jffs2.sh` mount bất kỳ `mtdblockN` nào tại `/usr/local/ct` → xác nhận `0x3A80000` là opt1/mtd9; ba vùng 16M/32M/2M khớp đúng thứ tự `opt1,ubifs,config`.

## 3. Phương án lấy lại (so sánh với ZTE)

- **A. Không vá firmware (rẻ, làm ngay):** mount các partition trống sẵn có bằng JFFS2:
  - `mtdblock10` (`ubifs`, 32 MB) -> +32 MB
  - `mtdblock8` (`opt0`, 8 MB) -> +8 MB
  Thêm một feature trong `/data/features/` (đã tự chạy lúc boot qua `/data/boot.sh`). Kernel có sẵn `jffs2` và `ubifs` trong `/proc/filesystems`. Đây là cách giống H196A (`mtd9 storage` mount rw tại `/mnt/storage`).
- **B. Lấy lại vùng lớn (~111 MB liên tục 0x6EC0000–0xDE00000):** vá chuỗi `mtdparts` trong kernel, ví dụ đổi `2m[config]` thành `2m[config],111m[storage]`, rồi ghi lại `tclinux`/`tclinux_slave` (đã có sẵn artifact vá trong thư mục này). **Lưu ý**: `reservearea` do kernel tự thêm sau cùng nên sẽ bị đẩy sang `0xDE00000` và đè vào 2 bản `ctromfile.cfg` dự phòng — cần xử lý (bớt size storage hoặc vá luôn chỗ thêm reservearea).
- **C. Giữ nguyên:** dùng 10,7 MB trống sẵn trong `/data` — không rủi ro.

Khác HV3601P: flash ở dạng plaintext (không dùng AES-ECB như rootfs ZTE), nên không cần thủ thuật CRC-neutral trên ciphertext; tuy nhiên vẫn phải giữ header/CRC của bank khi viết lại kernel.

## 4. Cờ phải tránh khi ghi

`0xDE40000`, `0xDE80000` (ctromfile.cfg dự phòng), `0xDF00000`, `0xEBA0000`, `0xFFE00000` — dữ liệu hãng nằm ngoài partition. Không ghi đè nếu cần rollback về stock.

## 5. Kết quả cuối cùng — đã triển khai (2026-12-19)

**Chọn phương án D: module kernel runtime** (thay vì A/B/C ở mục 3). Không vá firmware,
không ghi bootloader/kernel/rootfs, **không đụng vào bank B** theo yêu cầu.

### 5.1 Cách làm

Module `mtdadd.ko` (MIPS BE, kernel 3.18.21, tự định nghĩa `struct module`, không cần header)
gọi trực tiếp các symbol từ `/proc/kallsyms`:

| Symbol | Địa chỉ |
|---|---|
| `get_mtd_device_nm` | `0x802e658c` |
| `put_mtd_device` | `0x802e6378` |
| `mtd_add_partition` | `0x802ea678` |
| `mtd_del_partition` | `0x802e98b0` |

- Lấy `mtd_info` của `reservearea`, đọc con trỏ master tại offset `0x1D0`
  (`size=0x0E000000`, `erasesize=0x20000`).
- Tự dọn partition runtime cũ (index 13..30) bằng `mtd_del_partition()` rồi thêm mới.
- **Ngưỡng kích thước**: 16 MB / 64 MB / **104 MB (`0x06800000`) OK**;
  96 MB và 111 MB (`0x06F00000`) bị kernel từ chối `-EINVAL`. Dùng **104 MB**.
- `/dev` là squashfs read-only → tạo node block trong `/data/devnodes/mtdblock13` (31:13).
- Mount JFFS2 rw tại `/data/storage`.

**Mở rộng:** mount thêm 2 partition trống có sẵn trong bảng gốc, gom chung một chỗ:

| Mount point | Thiết bị | Kích thước | Trống |
|---|---|---|---|
| `/data/storage` | `/data/devnodes/mtdblock13` (mtd13 runtime, module tạo) | 104 MB | ~102 MB |
| `/data/storage1` | `/dev/mtdblock10` (`ubifs`, partition hãng để trống) | 32 MB | ~31 MB |
| `/data/storage2` | `/dev/mtdblock8` (`opt0`, partition hãng để trống) | 8 MB | ~7,5 MB |

`storage1`/`storage2` **không cần module hay MTD mới** — chỉ mount JFFS2 vào node
có sẵn. Tổng dung lượng mới **~138 MB**.

### 5.2 Cài đặt persistent (nằm trong `/data`, tồn tại sau reboot)

```
/data/mtdadd.ko                        module cuối (tên mtdadd9, 2648 B)
/data/devnodes/mtdblock13              node block 31:13
/data/features/30_storage/apply.sh     tự chạy lúc boot qua /data/boot.sh
/data/storage   /data/storage1   /data/storage2    (3 mount point JFFS2)
```

`apply.sh` idempotent: insmod nếu chưa có → mknod nếu thiếu → mount 3 partition
nếu chưa mount. Có retry 3 lần vì JFFS2 đôi khi `fork failed for GC thread` khi
mount liên tiếp; thực tế mount thành công ở lần 2.

### 5.3 Xác nhận sau khi rút điện reboot

| Kiểm tra | Kết quả |
|---|---|
| `cat /proc/uptime` | `268s` (đã reset thật) |
| `grep storage /proc/mtd` | `mtd13: 06800000 00020000 "storage"` ✅ |
| `lsmod \| grep mtdadd` | `mtdadd9` ✅ tự load |
| `mount \| grep storage` | 3 dòng: `storage`, `storage1`, `storage2` (đều `jffs2 (rw,relatime)`) ✅ |
| `df -k` (3 dòng mtdblock8/10/13) | ~102 MB + ~31 MB + ~7,5 MB = **~138 MB trống** |
| `/data/boot.log` | `[storage] insmod rc=0` / `storage1 rc=0` / `storage2 rc=0` / `ready` ✅ |
| Ghi/đọc thử | ghi/đọc OK ở cả 3 mount point ✅ |
| Partition test cũ | đã tự dọn, chỉ còn đúng `mtd13` ✅ |

=> **Thành công.** Đã lấy lại ~138 MB NAND mount rw mà không cần CH341A / USB TTL.

### 5.4 Dọn log trang quản trị

Trang quản trị đọc log qua `/boaroot/cgi-bin/syslog_tool.cgi`:
`LOG_DIR="/data/log"`, `LOG_FILE=messages|ponlog|wifilog`, chép sang
`/tmp/var/log/syslog/messages` để hiển thị. Đã truncate về 0 byte:

```
/data/log/messages  /data/log/messages.0|.1|.2
/data/log/wifilog   /data/log/wifilog.0|.1|.2
/data/log/obuspalog /data/log/signal.log
/tmp/var/log/syslog/messages   /var/log/syslog/messages
```

Dùng truncate (`: > file`) thay vì `rm` để giữ inode/quyền, không làm syslogd lỗi.
`/data` giảm từ 34% xuống ~28% dùng. `/data/boot.log` (log hook riêng) giữ nguyên.

Chi tiết build/deploy/rủi ro: `kernel-module/README.md`, nguồn `kernel-module/src/mtdadd.c`.
