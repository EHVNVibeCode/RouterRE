# Đóng gói lại JFFS2 cho rootfs mtd8 (HV3601P)

Tài liệu này ghi lại cách tạo một **image JFFS2 hoàn chỉnh** cho phân vùng rootfs
(`mtd8`, offset `0xA60000`, size `0x1040000` = 17.039.360 byte) từ chính image
dump trên máy thật, có chèn hook gọi `/usercfg/boot.sh`.

---

## 0. ✅ Đã thành công trên máy thật (2026-11-07)

Tài liệu đầy đủ về cách vá **in-place** rootfs đang nằm trên flash (AES-ECB,
CRC-neutral, không sửa header, U-Boot vẫn chấp nhận):
**[`mtd8_inplace_patch_vi.md`](mtd8_inplace_patch_vi.md)**.

Tóm tắt:

* AES key `HV3601P9ad923b86`, AES-128-ECB, áp từ offset 0 của từng phân vùng.
* Firmware có **2 bank** (A `0x700000`, B `0x2500000`); version header 0x200 B
  nằm ở cuối mỗi bank (`0x1AA0000` / `0x38A0000`).
* `@0x48` = `crc32(ciphertext rootfs)`, `@0x1fc` = `crc32(header[0:0x1fc])`.
* **Không được sửa header**: vá header (dù CRC tự nhất quán) làm U-Boot từ chối
  bank và fallback sang bank kia.
* Dùng **CRC-neutral**: thêm hook vào vùng trống block 129, mã hoá lại, rồi
  chỉnh 4 byte ciphertext cuối để `crc32(ciphertext rootfs)` vẫn bằng gốc
  `0x5B3F945D`; giữ header y nguyên.
* Chỉ ghi **1 erase block 128 KB** qua `/dev/mtd0` + `MEMERASE`; không ghi header.
* Kết quả: boot đúng bank A, `/etc/inittab` có
  `::once:/bin/sh /usercfg/boot.sh`, `/usercfg/boot.log` được tạo lúc uptime ~11 s.

Phần bên dưới là tài liệu cũ về **repack toàn bộ** image (dùng khi có programmer
hoặc muốn tạo image sạch).

---

## 1. Mục tiêu

* Không sửa `bootargs`, không remount rootfs.
* Chèn vào `/etc/inittab` một dòng:

  ```
  ::once:/bin/sh /usercfg/boot.sh
  ```

  BusyBox init chạy `once` **sau** `sysinit`, lúc đó `/usercfg` (mtd4) đã mount
  xong và ghi được → script nằm trên phân vùng rw, muốn đổi nội dung chỉ cần
  sửa file trên `/usercfg`, không phải flash lại rootfs.

---

## 2. Vì sao phải đóng gói lại

| Cách | Kết quả |
|---|---|
| Remount `mtdblock8` rw | Kernel ép `ro`, kể cả syscall `mount(2)` trực tiếp |
| Ghi thô `/dev/mtd8` | Trả `EIO`; dữ liệu vào nhưng đọc lại ra rác (OOB/ECC) |
| Append 1 node vào vùng trống | Đúng về định dạng, nhưng image gốc **đầy 100 %**, chỉ còn ~15 KB cuối block 129 và block này đang chứa symlink `/usr/bin/*` |
| **Đóng gói lại toàn bộ** | Image sạch, có 3 erase block trống, không phụ thuộc chỗ trống trên máy thật |

Ngoài ra bản append cũ sinh node với `nodetype = 0x8002`; kernel **bỏ qua**
node này (xem mục 3).

---

## 3. Định dạng node JFFS2 (đã kiểm chứng trên image thật)

```
magic = 0x1985 (LE: 85 19)
nodetype = JFFS2_FEATURE_INCOMPAT(0xC000)
         | JFFS2_NODE_ACCURATE(0x2000)
         | loại node (1 = DIRENT, 2 = INODE)
```

| Loại | Giá trị | Header | CRC |
|---|---|---|---|
| INODE | `0xE002` | 68 byte | `hdr_crc` (byte 0..7), `data_crc` (byte 60), `node_crc = crc32(byte 0..59)` |
| DIRENT | `0xE001` | 40 byte + tên | `hdr_crc` (0..7), `node_crc = crc32(0..31)`, `name_crc = crc32(tên)` |
| CLEANMARKER | `0x2003` | 12 byte | `hdr_crc` |

### Cái bẫy `0x8002`

`fs/jffs2/scan.c` không mask nodetype khi so sánh:

```c
if (!(je16_to_cpu(node->nodetype) & JFFS2_NODE_ACCURATE)) {
        /* node bị coi là obsolete -> dirty space */
}
switch (je16_to_cpu(node->nodetype)) {
case JFFS2_NODETYPE_INODE:   /* 0xE002, so sánh CHÍNH XÁC */
```

Vì vậy node `0x8002` (thiếu bit `0x2000` lẫn `0xC000`) bị coi là rác và **không
bao giờ được dùng**. Extractor offline dùng `nodetype & 0x1fff` nên không phát
hiện được lỗi này → dễ tưởng là đã vá thành công.

`jffs2_pack.py` sinh đúng `0xE002` / `0xE001`.

### Quy ước khác của image gốc (được giữ nguyên)

* `version` của inode: đếm lại từ 1 cho **từng inode** (1, 2, 3… cho từng page).
* `version` của dirent: bộ đếm tăng dần toàn cục.
* File thường: chia page 4096 byte, nén zlib (`compr = 6`), fallback `compr = 0`.
* Symlink: 1 node, `mode = 0120777`, data = target, `isize = len(target)`.
* Thiết bị ký tự/block: 1 node, `isize = 0`, `csize = dsize = 2`, data = 2 byte
  `major<<8 | minor` (giữ nguyên byte gốc từ image nguồn).
* Thư mục: 1 node, `isize = csize = dsize = 0`, `totlen = 68`.
* Inode 1 (root) **không** có node inode — giống image gốc.
* Padding giữa các node = `0xFF`, nhảy offset theo `PAD(totlen)` (bội số 4).
* Node **không được vượt quá cuối erase block** (`0x20000`).

---

## 4. Công cụ

Tất cả nằm trong `analysis/tools/`, viết bằng Python 3 thuần (chỉ dùng `zlib`,
`struct`, `binascii`) — **không cần mtd-utils / mkfs.jffs2**.

### `jffs2_pack.py` — packer

```powershell
python analysis\tools\jffs2_pack.py <image_goc> <image_ra> [--size 0x1040000] `
       [--set <path>=<file>]... [--hook] [--cleanmarkers] [--no-verify]
```

* Đọc image nguồn → dựng lại cây thư mục + metadata (mode/uid/gid/mtime,
  symlink, device node, hardlink).
* Áp `--set` / `--hook`.
* Ghi image mới: nén zlib mức 9, chia page 4096, không để node vượt erase block.
* Tự `verify`: đọc lại ảnh vừa tạo, so sánh **1530 đường dẫn**, mode/uid/gid/
  isize và nội dung từng file với cây nguồn.

`--hook` tự thêm dòng `::once:/bin/sh /usercfg/boot.sh` nếu chưa có.

### `jffs2_lint.py` — kiểm tra theo luật kernel

```powershell
python analysis\tools\jffs2_lint.py <image.bin>
```

Mô phỏng `jffs2_scan_eraseblock()`: `hdr_crc` tính trên `nodetype | 0x2000`,
bit ACCURATE, node không vượt block, `node_crc`/`name_crc`/`data_crc`, phần dư
phải là `0xFF`, thống kê used/dirty/free và số block trống.

### `nand_spare.py` — tách/gộp vùng spare (OOB)

```powershell
python analysis\tools\nand_spare.py info  <dump> [--page 2048] [--spare 64]
python analysis\tools\nand_spare.py split <dump> <data_out> <oob_out> [--layout auto|interleaved|separate]
python analysis\tools\nand_spare.py merge <data_in> <oob_in> <dump_out> [--layout interleaved|separate]
```

Chuyển dump NAND có spare ↔ (data-only + oob-only):

| Layout | Ý nghĩa | Size chip 128 MiB |
|---|---|---|
| `interleaved` | mỗi page = 2048 data + 64 OOB liền nhau | `0x8400000` = 138.412.032 |
| `separate` | toàn bộ data trước, toàn bộ OOB sau | `0x8400000` |

### `jffs2x.py`, `jffs2_crc_check.py`

Extractor và kiểm tra CRC đã dùng từ trước (982 file, 73 thư mục, 144 symlink,
331 device node, 0 missing).

---

## 5. Quy trình build

```powershell
cd Z:\VMShare\Router

# 1. Repack rootfs + hook
python analysis\tools\jffs2_pack.py router_live\mtd8_rootfs.bin `
       analysis\out\mtd8_rootfs_repack.bin --hook

# 2. Lint theo luật kernel
python analysis\tools\jffs2_lint.py analysis\out\mtd8_rootfs_repack.bin

# 3. Ghép full-flash 128 MB (11 phân vùng theo offset thật)
python analysis\tools\build_patched_flash.py `
       --rootfs analysis\out\mtd8_rootfs_repack.bin --prefix repack

# 4. (tuỳ chọn) giải nén đối chiếu
python analysis\tools\jffs2x.py analysis\out\mtd8_rootfs_repack.bin `
       0 0x1040000 analysis\out\_verify_repack
```

Bản **append tối thiểu** (chỉ thêm 1 node vào image gốc, ít thay đổi nhất):

```powershell
python analysis\tools\build_patched_flash.py            # -> *_patched.bin
```

---

## 6. Kết quả

| File | Size | SHA-256 |
|---|---|---|
| `analysis/out/mtd8_rootfs_repack.bin` | 17.039.360 | `3fa3d8d85c78fe2c7ac22333a8532fcabb1957a00621aaa9983296a4e5578bca` |
| `analysis/out/full_flash_repack.bin` | 134.217.728 | `ed502e986d4263d0c3eb4af2c061cd2a8cf8a9861c37a70740aa8a042f24333c` |
| `analysis/out/mtd8_rootfs_patched.bin` | 17.039.360 | `9d22403caa518961a1c9bc3bdfc9ab7fdc62b30804d2c0153470c2cca011f4c6` |
| `analysis/out/full_flash_patched.bin` | 134.217.728 | `3759f47128762c28a5b55b050910e365138b0e5eed61a74e9d0f10a5d875abb9` |

Repack:

```
used = 0xfdba98 (97.6 %), free = 0x64568 (401 KB)
block trống hoàn toàn: 3 (block 127, 128, 129)
inode node: 9774, dirent node: 1530
```

`/etc/inittab` sau khi vá (119 byte, `mode 0100755`, uid/gid 0):

```
::sysinit:/etc/rc
::respawn:/sbin/getty ttyAMA0 115200
::ctrlaltdel:/bin/umount -a -r

::once:/bin/sh /usercfg/boot.sh
```

---

## 7. Đã kiểm chứng những gì

* `jffs2_lint.py`: 0 lỗi trên cả 3 image (gốc, repack, patched) — mọi node hợp lệ
  theo luật kernel.
* `jffs2_crc_check.py`: `checked=9774 ok=9774 bad=0`.
* `jffs2x.py`: extract 982 file / 73 dir / 144 link / 331 device / 0 missing.
* So sánh cây giải nén repack với cây giải nén ảnh gốc: **1126/1126 file giống
  nhau**, chỉ khác `etc/inittab` (đúng như thiết kế).
* `jffs2_pack.verify()`: 1530 đường dẫn, mode/uid/gid/isize khớp, 0 lỗi.
* Full-flash: 11/11 vùng khớp với dump gốc (trừ mtd8 đã thay có chủ đích).

---

## 8. Cách nạp

> **Quan trọng:** `mtd8_rootfs.bin` dump từ `/dev/mtd8` chỉ có **vùng dữ liệu**
> (2048 byte/page), **không có OOB/spare (64 byte/page)**. NAND trên máy:
> `writesize=2048`, `oobsize=64`, `erasesize=0x20000`, `subpage=2048`,
> `ecc_step=512`, `ecc_strength=1`, `bad_blocks=0`.
> Vì vậy **không thể** dùng `dd`/`mtdblock` để ghi ra chip rồi mong boot được.

### 8.0 Quy trình tự động với dump của programmer

`jffs2_pack.py` nhận **dump mtd8 dạng data-only** và xuất ra **dump đã vá** —
không phải làm thủ công. Nếu bạn có dump full-chip (có spare), chỉ thêm 2 lệnh
`nand_spare.py` ở đầu/cuối:

```powershell
cd Z:\VMShare\Router

# (1) tách dump full-chip có spare -> data + oob  (bỏ qua nếu đã có data-only)
python analysis\tools\nand_spare.py split dump_full_with_spare.bin `
       full_data.bin full_oob.bin

# (2) repack rootfs + hook (tự verify)
python analysis\tools\jffs2_pack.py router_live\mtd8_rootfs.bin `
       mtd8_rootfs_repack.bin --hook

# (3) ghép full-flash 128 MB data-only
python analysis\tools\build_patched_flash.py `
       --rootfs mtd8_rootfs_repack.bin --prefix repack

# (4) gộp lại thành file có spare để nạp
python analysis\tools\nand_spare.py merge full_flash_repack.bin full_oob.bin `
       flash_full_with_spare.bin
```

Kết quả `flash_full_with_spare.bin` = `0x8400000` (138.412.032 byte) nếu chip
128 MiB. `nand_spare.py info` in ra layout và số page để kiểm tra trước.

### 8.1 Programmer (T48 / TL866 / CH341…) — khuyến nghị

1. Tháo chip NAND, đọc **toàn bộ chip kèm OOB** ("read with spare area").
   Lưu bản gốc làm rollback. Kiểm tra bằng:
   `python analysis\tools\nand_spare.py info <dump>`.
2. Xác định offset của mtd8 trong toàn chip: `0xA60000` (tính từ đầu vùng dữ liệu
   của chip, theo layout đã đọc từ `/sys/class/mtd/mtdN/offset`).
3. Chọn 1 trong 2 đường:

   | Programmer | File nạp | Ghi chú |
   |---|---|---|
   | Có **tự tính ECC** (ECC generate/auto) | `full_flash_repack.bin` (128 MB data-only) | Đơn giản nhất, **khuyến nghị** |
   | Ghi **nguyên xi** cả spare | `flash_full_with_spare.bin` | OOB của page đã đổi vẫn là ECC cũ → **phải** bật recalculate ECC, nếu không sẽ lỗi đọc |

   > `full_flash_repack.bin` chỉ chứa vùng dữ liệu; OOB để programmer sinh.
   > `flash_full_with_spare.bin` chứa OOB **của bản dump gốc** — chỉ đúng cho
   > các page không thay đổi. Toàn bộ vùng mtd8 đã bị viết lại nên ECC ở đó
   > **không còn hợp lệ**; đừng nạp file này ở chế độ "write spare as-is".

4. Cắm lại, boot, kiểm tra `/usercfg/boot.log`.

Nếu programmer không hỗ trợ "giữ OOB" và cũng không tự sinh ECC: dùng bản
**append tối thiểu** `mtd8_rootfs_patched.bin` (chỉ 1 page thay đổi + 3 page rác
đã ghi trên máy thật), rồi chỉ cần tính lại ECC cho đúng page đó.


### 8.2 Chỉ ghi mtd8

Chỉ khả thi nếu có công cụ ghi NAND ở mức chip (không qua MTD) hoặc bootloader
có lệnh `nand write` kèm ECC. Ghi qua `/dev/mtd8` trên Linux đã thất bại
(`EIO`, dữ liệu đọc lại là rác) — xem `analysis/notes/nand_page_write.txt`.

### 8.3 Trên thiết bị (đã thử, không dùng được)

```
MEMERASE hoạt động (đã erase mtd11), write trang 2048 hoạt động trên mtd11,
nhưng write lên mtd8 trả EIO và đọc lại ra rác với ecc_failures=0.
```

---

## 9. Cảnh báo

* **Sao lưu trước khi ghi**: `router_live/mtd*.bin` + một bản dump full-chip có OOB.
* Sai `erasesize` (0x20000) hoặc để node vượt block → kernel báo
  `"Node at 0x... would run over the end of the erase block"` và bỏ node.
* Thiếu bit `JFFS2_NODE_ACCURATE` → node bị coi là obsolete, **im lặng**.
* `mtd8` là phân vùng **rootfs read-only**; đừng kỳ vọng ghi được sau khi boot.
* Không sửa `bootargs` / Bootloader (đã chứng minh làm router không boot).
* Nếu sai, kernel có thể vẫn boot nhưng thiếu file → treo ở `/etc/rc`.

### Về 3 erase block trống ở cuối

Image gốc **không có** cleanmarker; khi mount read-only kernel xử lý block
toàn `0xFF` bằng `BLK_STATE_ALLFF` (đưa vào `erase_pending_list`) và vẫn mount
bình thường vì `used_size > 0`. Không cần `--cleanmarkers`.

---

## 10. Rollback

1. Programmer: ghi lại bản dump full-chip có OOB đã lưu ở bước 1.
2. Nếu chỉ ghi mtd8: ghi lại `router_live/mtd8_rootfs.bin` (17.039.360 byte) vào
   đúng offset, giữ OOB gốc.
3. Kiểm tra sau khi cắm lại: telnet vào, so `sha256` của `/dev/mtd8` (đọc ra)
   với bản dump — lưu ý chỉ so được vùng dữ liệu.

---

## 11. `/usercfg/boot.sh`

Mẫu ở `analysis/out/usercfg_boot.sh`. Chép lên router:

```
/usercfg/boot.sh     (không cần +x, init gọi qua /bin/sh)
```

Nội dung mặc định chỉ ghi log vào `/usercfg/boot.log` để xác nhận hook chạy,
kèm ví dụ bật `telnetd` và gọi script phụ. Sửa file này **không cần flash lại
rootfs**.

---

## 12. Việc còn lại

* [ ] Có bản dump full-chip **kèm OOB** để lập kế hoạch ghi an toàn.
* [ ] Xác nhận thuật toán ECC/OOB của SoC (BCH?) nếu muốn programmer tự sinh ECC.
  Có dump thật thì có thể dò ngược thuật toán từ OOB của các page đã biết dữ liệu
  (thêm lệnh `ecc_probe` vào `nand_spare.py`).
* [ ] Test boot thật với `mtd8_rootfs_repack.bin` (hoặc bản `_patched`) sau khi
  có đường ghi tin cậy.
* [ ] Sau khi boot thành công: kiểm tra `/usercfg/boot.log`, xác nhận
  `/etc/inittab` trên thiết bị có dòng hook.

### Ghi chú về số page thay đổi

| Bản | Page khác so với dump gốc |
|---|---|
| `mtd8_rootfs_patched.bin` (append) | **1** page duy nhất: `0x103c000` |
| `mtd8_rootfs_repack.bin` | 8313 / 8320 page |

→ Nếu programmer ghi nguyên xi spare và bạn chỉ muốn thay đổi tối thiểu, bản
`_patched` chỉ cần ECC đúng cho 1 page.


---

### Phụ lục: lệnh kiểm tra nhanh

```powershell
python analysis\tools\jffs2_lint.py       analysis\out\mtd8_rootfs_repack.bin
python analysis\tools\jffs2_crc_check.py  analysis\out\mtd8_rootfs_repack.bin
python analysis\tools\jffs2_getfile.py    analysis\out\mtd8_rootfs_repack.bin etc/inittab
```

`jffs2_getfile.py` in ra `node off=... ver=... mode=...` và nội dung file, dùng
để kiểm tra nhanh node inittab đã đúng chưa.
