# Mở rộng phân vùng `other` (mtd11) 2 MB → 44 MB trên HV3601P V9.2

Tài liệu kỹ thuật cho thay đổi **runtime** (chỉ trong RAM), không ghi vào
kernel / version header / partition table. Reboot là hoàn nguyên.

- Firmware: `V9.2.0P4_VN1`, Linux `4.1.25`, NAND SPI 128 MB.
- Kết quả: `other` = `0x02C00000` (44 MiB) @ `0x04300000`, kết thúc đúng
  `0x06F00000` (ngay trước `cuInformbin` = mtd9).
- Mount: `/dev/mtdblock11` → `/mnt/other` (JFFS2, `df -k` = **45056 KB**).

---

## 1. Vì sao không sửa kernel / header / mtdparts

Đã thử và loại bỏ:

| Hướng | Kết quả |
|---|---|
| `mtdparts=` / module parameter | `/sys/module/zx_denali_nand/parameters/` chỉ có `onfi_timing_mode`; `denali_init` gọi thẳng `add_mtd_partitions()` nên **bỏ qua mọi parser** (cmdlinepart) |
| Sửa kernel + header | U-Boot xác thực bank bằng cơ chế ngoài CRC (hash/signature ở vùng kín, nghi `mtd2` blob 256 B); field `0x3c` = `0x591134ef` không khớp CRC32 nào đã biết → gần như không thể |
| Sửa bảng phân vùng trong flash | `phy_partition` là dữ liệu driver, không phải parser chuẩn |

Cách duy nhất rẻ và lặp lại được: **sửa `mtd_info.size` của mtd11 trong RAM**
qua `/dev/mem`, giữ nguyên mọi thứ trong flash.

---

## 2. Tìm `mtd_info` của mtd11 (ổn định qua reboot)

Địa chỉ `mtd_info` thay đổi mỗi lần boot (heap), **không hardcode được**.
Nhưng `mtd_idr` nằm trong BSS nên cố định:

```
mtd_idr                @ 0xC06A6A68      (VA; phys 0x406A6A68)
  idr_rt.rnode         @ +0x04
  rnode (radix node)   VA → phys = VA − 0x80000000
  slots[]              @ rnode + 0x08, slot[i] = rnode + 0x08 + 4*i
  slot[11]             = mtd_info của mtd11
mtd_info.size          @ +0x08  (u64, dùng 32 bit thấp)
mtd_info.erasesize     @ +0x10  = 0x20000
mtd_info.writesize     @ +0x14  = 0x800
mtd_info.index         @ +0x3C  = 11
```

Cơ sở: disassembly `add_mtd_device` (`c0223010`) nạp `r0 = 0xC06A6A68` rồi gọi
`idr_alloc`, và `ldr r0, [r0, #4]` trong `idr_find` xác nhận `rnode` ở `+4`.

Kiểm chứng thực tế một boot:

```
idr @406a6a68 : b0 a5 06 ce ...              -> rnode VA 0xCE06A5B0
node @4e06a5b0: slot[11] @ +0x34 = 0xCD81D400 -> mtd_info VA
mtd_info @4d81d400:
  +0x08 = 00 00 20 00  -> size 0x00200000
  +0x10 = 00 00 02 00  -> erasesize 0x20000
  +0x14 = 00 08 00 00  -> writesize 0x800
  +0x3C = 0b 00 00 00  -> index 11
```

Boot sau, cả `rnode` và `mtd_info` đều đổi địa chỉ → ELF phải tự dò mỗi lần.

---

## 3. `mtd11_patch.elf`

Sinh bằng `tools/make_mtd11_patch.py` (Python thuần, không cần toolchain ARM).
ELF ARM32 tĩnh, chỉ dùng syscall EABI: `open=5`, `read=3`, `write=4`,
`lseek=19`, `close=6`, `exit=1`.

Luồng:

1. `open("/dev/mem", O_RDWR)`
2. `lseek` + `read` tại **phys** `0x406A6A6C` → `rnode`
3. `phys = rnode − 0x80000000`; đọc `slot[11]` → `mtd_info` VA
4. Kiểm tra `mtd_info`:
   * `size == 0x00200000`
   * `erasesize == 0x20000`
   * `writesize == 0x800`
   * `index == 11`
5. Ghi 4 byte `0x02C00000` vào `mtd_info.size`
6. `exit(0)`

Mã lỗi (boot.log ghi lại `rc`):

| rc | Ý nghĩa |
|---|---|
| 0 | OK |
| 1 | không mở được `/dev/mem` |
| 2 | không đọc được `rnode` |
| 3 | không đọc được `slot[11]` |
| 4 | không đọc được `size` |
| 5 | size hiện tại ≠ `0x200000` (bỏ qua, idempotent) |
| 6 | ghi thất bại |
| 7/8/9 | erasesize / writesize / index sai → **không ghi** |

Nhờ kiểm tra 4 trường, nếu firmware/kernel khác làm lệch cấu trúc, ELF
**từ chối ghi** thay vì ghi bừa vào RAM.

Ghi chú quan trọng: phải `lseek` tới **địa chỉ vật lý** (`VA − 0x80000000`).
Dùng VA (`0xC06A6A68`) sẽ thành offset âm → `lseek` trả `-EINVAL` (đây là lỗi
đã gặp và sửa trong quá trình phát triển).

---

## 4. Hook boot

`/etc/inittab` (rootfs mtd8, bản vá CRC-neutral) có:

```
::once:/bin/sh /usercfg/boot.sh
```

`/usercfg/boot.sh` (mtd4, rw) mỗi boot:

1. copy `/usercfg/mtd11_patch.elf` → `/tmp`, chmod 755, chạy
2. ghi `rc` + `/proc/mtd` vào `/usercfg/boot.log`
3. `mkdir -p /mnt/other`; `mount -t jffs2 /dev/mtdblock11 /mnt/other`
4. ghi kết quả mount + `df -k` vào log

Chạy lần hai trên máy đã patch: ELF trả `rc=5` (size đã là 44 MB) → không ghi
lại, vẫn mount bình thường. Hook idempotent.

---

## 5. Kiểm chứng đã thực hiện

| Test | Kết quả |
|---|---|
| Patch + `/proc/mtd` | `mtd11: 02c00000 00020000 "other"` |
| `df -k /mnt/other` | `45056` KB |
| Ghi 3.5 MB rồi so `cmp` | khớp |
| Ghi 10.6 MB (kernel1×2 + kernel2, incompressible) | `CMP=0` |
| Reboot → đọc lại 10.6 MB | `CMP_BIG=0`, dữ liệu bền |
| Fill 79 % (35 MB) → xoá 10 MB → ghi tiếp | JFFS2 GC hoạt động, `cmp` khớp |
| Fill 100 % (`44872/45056` KB) | `ENOSPC` đúng, không hỏng FS |
| Reboot ở 87 % → so 4 file lớn (10.6+10.6+3.5+10.6 MB) | tất cả `cmp=0` |
| Biên trên: block cuối `0x6EE0000` | node JFFS2 hợp lệ (`85 19 02 e0 ...`) |
| `0x6F00000` (đầu `cuInformbin`) | vẫn `FF` — không bị ghi đè |
| `/CuInform/bin` | mount bình thường, dùng 384 KB |
| Auto-boot sau nhiều lần reboot | `mtd11_patch rc=0` + mount OK mỗi lần |

Sau test, các file lớn được xoá; phân vùng còn `README.txt` (875 B) và
`df` ≈ 1296 KB used.

---

## 6. Rollback

* **Mềm (khuyến nghị):** reboot. `mtd_info.size` nằm trong RAM → trở về 2 MB.
  Dữ liệu đã ghi trong vùng `0x4300000..0x6F00000` **vẫn còn trên flash**,
  chỉ bị "ẩn" khi mount 2 MB.
* **Tắt hẳn:** xoá `/usercfg/mtd11_patch.elf`. Hook sẽ log `rc≠0`, mount 2 MB
  như cũ. (Muốn bỏ cả hook: khôi phục block 129 gốc của rootfs —
  xem `docs/mtd8_inplace_patch_vi.md`.)
* Không có thay đổi nào trong partition table / version header / kernel,
  nên không cần khôi phục flash.

---

## 7. Rủi ro & lưu ý

* **JFFS2 mount qua `/dev/mtdblock11` dùng `mtd->size`**, nên đọc/ghi file qua
  `/mnt/other` vượt 2 MB hoạt động bình thường. Nhưng **capacity của block
  device vẫn là 2 MB**; đừng ghi trực tiếp vào `/dev/mtdblock11` quá 2 MB khi
  chưa patch. Sau khi patch, `/dev/mtd11` (char) dùng size mới.
* Không format / ghi mtd9 (`cuInformbin`): vùng `other` kết thúc đúng
  `0x6F00000`, không chồng lấn.
* Nếu đổi firmware/kernel: `mtd_idr` có thể đổi địa chỉ. Các kiểm tra
  `size/erasesize/writesize/index` sẽ chặn ghi sai; khi đó cần dò lại
  `add_mtd_device` / `idr_find` như mục 2.
* Không dùng `dd` (BusyBox thiếu); dùng `hexdump` (`-s` hex, `-n` thập phân)
  hoặc `cat`/`cmp`.
* Flash NAND chịu ghi/xoá bình thường; JFFS2 tự wear-level trong 44 MB.
  Dữ liệu nằm ngoài 2 MB sẽ không hiển thị nếu hook không chạy — nhưng
  **không mất**, chỉ cần patch lại là thấy.

---

## 8. File liên quan

```
analysis/tools/make_mtd11_patch.py    sinh ELF (nguồn)
analysis/tools/test_mtd11_patch.py    push + chạy thử + remount + cmp
analysis/tools/diag_mtd11.py          ELF chẩn đoán từng bước đọc /dev/mem
analysis/out/mtd11_patch.elf          ELF hoàn chỉnh (nạp vào /usercfg)
analysis/out/boot.sh                  hook hoàn chỉnh (nạp vào /usercfg)
analysis/notes/mtd11_final_state.txt  ảnh chụp trạng thái cuối
```
