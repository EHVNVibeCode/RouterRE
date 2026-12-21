# vG-421WD — lấy lại dung lượng NAND bằng kernel module (runtime)

## Kết quả đạt được

Tổng **~138 MB** dung lượng mới, gom tại `/data/storage*`, tất cả JFFS2 rw:

| Mount point | Nguồn | Dung lượng | Trống |
|---|---|---|---|
| `/data/storage` | `mtd13 "storage"` (runtime, module tạo) @ `0x6EC0000–0xD6C0000` | 104 MB | ~102 MB |
| `/data/storage1` | `/dev/mtdblock10` = `ubifs` (partition trống sẵn của hãng) | 32 MB | ~31 MB |
| `/data/storage2` | `/dev/mtdblock8` = `opt0` (partition trống sẵn của hãng) | 8 MB | ~7,5 MB |

`storage1`/`storage2` là partition có sẵn trong bảng gốc, chỉ cần mount — **không cần
module, không tạo MTD mới**. `storage` là vùng ngoài bảng, do module tạo runtime.

**Không ghi vào bootloader / kernel / rootfs / bank B.** Reboot là mất `mtd13`,
nhưng script boot tạo lại cả ba mount.

## Cơ chế

Module `mtdadd.ko` gọi trực tiếp các symbol từ `/proc/kallsyms` (địa chỉ cố định,
kernel 3.18.21, MIPS BE):

| Symbol | Địa chỉ |
|---|---|
| `get_mtd_device_nm` | `0x802e658c` |
| `put_mtd_device` | `0x802e6378` |
| `mtd_add_partition` | `0x802ea678` |
| `mtd_del_partition` | `0x802e98b0` |

- Lấy `mtd_info` của `reservearea`, đọc con trỏ master tại offset `0x1D0`
  (`size=0x0E000000`, `erasesize=0x20000`).
- Gọi `mtd_add_partition(master, "storage", 0x6EC0000, 0x6800000)`.
- Trước khi thêm, module gọi `mtd_del_partition()` cho index 13..30 để tự dọn.
- `struct module` tự định nghĩa: size 320, `name` @`0x0C`, `init` @`0xC0`.
- `vermagic=3.18.21 SMP mod_unload MIPS32_R2 32BIT `.

> Lưu ý: 111 MB (`0x6F00000`) bị kernel từ chối (`-EINVAL`); 104 MB là ngưỡng lớn
> nhất tìm được.

## Cài đặt trên router (đã làm)

```
/data/mtdadd.ko                        (2648 B, module cuối, tên mtdadd9)
/data/devnodes/mtdblock13              (node block 31:13, vì /dev là read-only)
/data/features/30_storage/apply.sh     (chạy tự động lúc boot qua /data/boot.sh)
/data/storage   /data/storage1   /data/storage2   (3 mount point)
```

`apply.sh` đảm nhận: insmod (nếu chưa có), `mknod` node cho mtd13, mount cả ba
bằng JFFS2 — idempotent, có retry 3 lần (JFFS2 đôi khi lỗi fork GC thread khi
mount nhiều partition liên tiếp). `mtd8`/`mtd10` dùng thẳng `/dev/mtdblock8|10`
có sẵn, không cần tạo node.

## Build lại (trên PC)

```
cd Z:\VMShare\Router\vG-421WD\kernel-module
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Cần Zig có sẵn tại `C:\dev\toolchains\zig-x86_64-windows-0.17.1`.
Header trong `headers/` đã tải về (gregkh/linux v3.18.21, tổng vài trăm KB),
một số file được stub chỉ để tính layout — **không dùng để build module**.

Deploy: serve thư mục `build/` bằng `python -m http.server 8000`, rồi trên router:

```
wget -q -O /data/mtdadd.ko http://<PC_IP>:8000/mtdadd.ko
wget -q -O /data/features/30_storage/apply.sh http://<PC_IP>:8000/apply.sh
chmod 755 /data/features/30_storage/apply.sh
/data/features/30_storage/apply.sh
```

## Kiểm tra sau reboot (rút điện)

```
cat /proc/uptime
grep storage /proc/mtd          # mtd13: 06800000 ... "storage"
lsmod | grep mtdadd             # mtdadd9
mount | grep storage            # 3 dòng: storage, storage1, storage2
df -k | grep -E 'mtdblock(8|10|13)'   # ~102M + ~31M + ~7,5M
tail -20 /data/boot.log         # [storage] ... insmod rc=0 / storage1 rc=0 / storage2 rc=0 / ready
```

## Rủi ro /limits

- Địa chỉ symbol cứng: nếu firmware/kernel đổi, module phải build lại.
- Module tự dọn mọi partition index 13..30 có cùng master.
- Không đụng vào bank B (slave) theo yêu cầu.
- Dữ liệu trên `/data/storage` nằm ngoài partition table gốc → backup riêng nếu cần.
