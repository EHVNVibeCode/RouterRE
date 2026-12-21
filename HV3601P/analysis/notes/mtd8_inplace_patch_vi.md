# Vá in-place rootfs mtd8 (AES-ECB + JFFS2) — phương pháp CRC-neutral

**Trạng thái: ĐÃ THÀNH CÔNG trên máy thật (2026-11-07).**

Router boot đúng bank A, `/etc/inittab` có hook `::once:/bin/sh /usercfg/boot.sh`,
`/usercfg/boot.log` được tạo lúc uptime ~11 s.

Tài liệu này ghi lại toàn bộ cơ chế đã kiểm chứng: mã hoá AES, layout 2 bank,
version header, logic chọn/fallback bank của U-Boot, và cách vá rootfs **mà
không sửa header** để U-Boot vẫn chấp nhận.

---

## 1. Sơ đồ flash thật (128 MiB, data-only)

| Vùng | Offset | Size | Ghi chú |
|---|---|---|---|
| Bootloader (mtd1) | `0x000000` | `0x100000` | Bị mã hoá, **không** giải bằng AES key bên dưới |
| tag (mtd2) | `0x100000` | `0x100000` | Plaintext, chứa factory info + blob 256 B entropy cao |
| wifi (mtd3) | `0x200000` | `0x100000` | |
| usercfg (mtd4) | `0x300000` | `0x200000` | JFFS2 rw — đặt `boot.sh` ở đây |
| defcfg (mtd5) | `0x500000` | `0x200000` | |
| **Bank A** kernel | `0x700000` | `0x360000` | uImage (có 0x20 byte prefix) |
| **Bank A** rootfs | `0xA60000` | `0x1040000` | AES-ECB |
| **Bank A** header | `0x1AA0000` | `0x20000` | Version header 0x200 B |
| **Bank B** kernel | `0x2500000` | `0x360000` | uImage |
| **Bank B** rootfs | `0x2860000` | `0x1040000` | AES-ECB |
| **Bank B** header | `0x38A0000` | `0x20000` | Version header 0x200 B |
| cuInformbin (mtd9) | `0x4300000` | `0x500000` | |
| cuInformconf (mtd10) | `0x4800000` | `0x100000` | |
| other (mtd11) | `0x4900000` | `0x200000` | |

\* Kích thước phân vùng trong `/proc/mtd` thay đổi theo bank đang boot
(`kernel1`/`kernel2` = `0x360000` cho bank hiện tại, `0x1E00000` cho bank kia),
nhưng layout vật lý bên trong mỗi bank luôn là kernel `0x360000` + rootfs `0x1040000`.

Layout trong bank (giống nhau cho A và B):

```
bank_base + 0x000000 : kernel  (0x360000)
bank_base + 0x360000 : rootfs  (0x1040000 = 130 erase block × 0x20000)
bank_base + 0x13A0000: version header (0x200 B, nằm trong erase block 0x20000)
```

* Bank A: `bank_base = 0x700000`  → rootfs `0xA60000`, header `0x1AA0000`
* Bank B: `bank_base = 0x2500000` → rootfs `0x2860000`, header `0x38A0000`

Rootfs **ciphertext ban đầu của A và B giống hệt nhau**.

---

## 2. Mã hoá AES

```
key      = "HV3601P9ad923b86"   (16 byte ASCII)
mode     = AES-128-ECB, không IV, không padding
phạm vi  = áp từ offset 0 của TỪNG image phân vùng (kernel, rootfs)
```

Kiểm chứng:

* Giải mã toàn bộ mtd8 (0x1040000) → sha256 `986fbe10…` (khớp `router_live/mtd8_rootfs.bin`).
* Giải mã mtd6 (kernel A) → uImage hợp lệ tại offset `0x20`.
* Giải mã mtd8 trên máy → đúng plaintext JFFS2 đã vá.

Key nằm trong kernel tại symbol `zte_token` (`0xC06966A0`).

> `mtd1` (U-Boot) **không** giải được bằng key này (đã thử ECB toàn bộ 1 MiB,
> không thấy `U-Boot` / `bootcmd` / `versioninfo`). Bootloader dùng cơ chế khác.

### Phân biệt `/dev/mtd0` và `/dev/mtd8` trên máy đang chạy

* `/dev/mtd8` (rootfs) là **view đã giải mã**: driver crypto giải mã khi đọc,
  nên `hexdump /dev/mtd8` ra **plaintext JFFS2** (đây là nguồn của
  `router_live/mtd8_rootfs.bin`).
* `/dev/mtd0` (Whole flash) cho **ciphertext thô**.
* Vì vậy muốn đọc/ghi đúng ciphertext phải qua `/dev/mtd0`; ghi qua `/dev/mtd8`
  trả `EIO`.

---

## 3. Version header (0x200 byte, plaintext) — **bất biến**

Header nằm ở đầu erase block header của mỗi bank. Các field (little-endian):

| Offset | Ý nghĩa | A | B |
|---|---|---|---|
| `0x08` | UpgradeKey1 | `0x239` | `0x239` |
| `0x0c` | UpgradeKey2 | `0x2d` | `0x2d` |
| `0x10` | chuỗi version | `"V9.2.0P4_VN1"` | giống |
| `0x30` | offset header trong bank | `0x13A0000` | `0x13A0000` |
| `0x34` | độ dài vùng kernel (≈ uImage size + 0x42) | `0x34D8F0` | `0x34D8F0` |
| `0x38` | `0x334` | | |
| `0x3c` | `0x591134EF` | | |
| `0x40` | rootfs size | `0x1040000` | `0x1040000` |
| `0x44` | `0x360314` (rootfs offset trong bank + 0x314) | | |
| `0x48` | **crc32(ciphertext rootfs)** | `0x5B3F945D` | `0x5B3F945D` |
| `0x4c` | `0x700000` | | |
| `0x1e0..0x1ec` | `[0x700000, 0x2500000, 0x2500000, 0x4300000]` | | |
| `0x1f0` | **base của bank** | `0x700000` | `0x2500000` |
| `0x1f4` | `3` | | |
| `0x1f8` | `1` | | |
| `0x1fc` | **crc32(header[0:0x1fc])** | `0x36FAFF44` | `0x5751D412` |

Header A và B **chỉ khác nhau** ở:

* `0x1f0..0x1f3` — base bank
* `0x1fc..0x1ff` — CRC header

Không có chữ ký số trong 0x200 byte này; vùng `0x11c..0x1ef` toàn `0`.

CRC dùng chuẩn **zlib CRC-32** (poly `0xEDB88320`, init `0xFFFFFFFF`, xorout
`0xFFFFFFFF`), tức `zlib.crc32(data) & 0xFFFFFFFF`.

---

## 4. U-Boot chọn bank và fallback như thế nào

Bằng chứng thu được:

1. U-Boot ghi biến môi trường `versioninfo` vào `mtd1 @ 0xC0000`:

   ```
   U-Boot V1.0.0 20240402171333 <bank_base> <index> 0xaf <byte>
   ```

   `<index>` = `0` cho bank A (`0x700000`), `1` cho bank B (`0x2500000`).

   `/proc/cmdline` nối thêm đúng chuỗi này sau dấu `;`.

2. `/proc/zte/verinfo/versionstates` phản ánh bank đang boot + bank dự phòng:

   ```
   currentverphyaddr : 0x00700000     curverheaderaddr : 0x01AA0000
   backverphyaddr    : 0x02500000     backverheaderaddr: 0x038A0000
   curversignsize    : 0x00000000     maxversionum     : 3
   ```

3. RAM (`gs_ztebootinfo` @ `0xC0696DDC`, đọc qua `/dev/mem` tại phys
   `addr − 0xC0000000 + 0x40000000`) chứa magic `CCCCCCCC 55555555 AAAAAAAA
   11111111`, `"V1.0.0"`, và bảng entry 540 byte/mục với
   `phyaddr / headeraddr / IsCurrent / kernelStart / fsStart`.

4. **Fallback đã chứng minh thực tế**: khi bank đang là "current" bị U-Boot
   từ chối, U-Boot boot bank kia và cập nhật lại `versioninfo`.

---

## 5. Phát hiện quan trọng: **không được sửa header**

Thí nghiệm 1 (thất bại):

* Vá rootfs bank B (thêm hook) **và** cập nhật header:
  `@0x48 = 0x2DC027B5` (crc32 ciphertext mới), `@0x1fc = 0x4156B8F7`
  (header self-CRC tính lại đúng).
* Reboot → U-Boot **từ chối bank B**, fallback boot bank A nguyên gốc.
* Kiểm tra: header tự nhất quán, CRC đúng chuẩn, **không** có chữ ký trong header.

Thí nghiệm 2 (thành công):

* Vá đúng nội dung đó nhưng **giữ nguyên 100% header** (và giữ CRC toàn rootfs
  bằng gốc — xem mục 6) → U-Boot **chấp nhận** bank A.

Kết luận thực nghiệm:

> U-Boot xác thực **header** bằng một cơ chế khác ngoài CRC nội bộ (khả năng cao
> là hash/chữ ký lưu ở `mtd2` tag hoặc vùng kín khác — `mtd2` có blob 256 B
> entropy cao). Vì vậy **mọi thay đổi header đều bị từ chối**, dù CRC tự nhất quán.
>
> Ngược lại, **nội dung rootfs chỉ bị kiểm tra bằng `crc32(ciphertext) == @0x48`**.
> Nếu giữ được đẳng thức này thì sửa nội dung rootfs (kể cả JFFS2) vẫn được chấp nhận.

Đây là cơ sở của phương pháp **CRC-neutral**.

---

## 6. Phương pháp CRC-neutral

### Ý tưởng

Ta cần thêm node JFFS2 (hook) vào plaintext rootfs, mã hoá lại, nhưng:

* header giữ nguyên (đặc biệt `@0x48`, `@0x1fc`);
* `crc32(ciphertext rootfs mới) == 0x5B3F945D` (giá trị gốc).

Vì `crc32` là hàm **affine trên GF(2)** khi cố định phần prefix, ta có thể chọn
4 byte cuối của ciphertext để "hấp thụ" sai lệch CRC.

### Công thức

Gọi `C` là ciphertext mới sau khi thay block 129 (đã mã hoá lại). Đặt:

```
prefix = C[0 : len-4]
base   = crc32(prefix + 00 00 00 00)
basis[i] = crc32(prefix + (1<<i)) XOR base     với i = 0..31
d      = 0x5B3F945D XOR base
```

Giải hệ tuyến tính 32 ẩn trên GF(2):

```
basis[i] · x = d        (x là 32 bit của 4 byte cuối)
```

Bằng khử Gauss, tìm `suffix`. Kiểm tra `crc32(prefix + suffix) == 0x5B3F945D`.
Ghi `suffix` vào 4 byte cuối ciphertext.

### Hệ quả

* Chỉ **4 byte ciphertext cuối** bị đổi thêm (ngoài vùng hook).
* AES-ECB giải mã block 16 byte cuối thành **16 byte rác** trong plaintext
  (vùng trống cuối phân vùng, sau node cuối cùng ở `0x1C3C3`).
* JFFS2 coi phần đuôi không phải `0xFF` này là **dirty space** và bỏ qua —
  đã kiểm chứng mount thành công, `jffs2_crc_check` báo **9555/9555 node OK**.
* Đã kiểm tra không có magic `0x1985` giả ở vị trí 4-byte-aligned trong vùng rác.

### Vì sao không đặt 4 byte chỉnh ở chỗ khác?

Chỉ những byte **ciphertext** mới cho quan hệ tuyến tính với CRC. Nếu chọn byte
plaintext thì map plaintext → ciphertext là phi tuyến (AES), phải brute-force
2^32. Chọn 4 byte ciphertext cuối là cách duy nhất gọn và chắc chắn.

---

## 7. Quy trình đã chạy (tái lập được)

### 7.1 Chuẩn bị plaintext có hook

Node hook được chèn vào **vùng trống cuối erase block 129** của rootfs gốc
(không đụng node khác):

```
rootfs offset 0x1020000 + 0x1C308  = 0x103C308
magic=0x1985  nodetype=0xE002 (INODE)  totlen=187 (0xBB)
ino=491  version=2  isize=119
nội dung /etc/inittab:
    ::sysinit:/etc/rc
    ::respawn:/sbin/getty ttyAMA0 115200
    ::ctrlaltdel:/bin/umount -a -r

    ::once:/bin/sh /usercfg/boot.sh
```

### 7.2 Build bản CRC-neutral

```powershell
cd Z:\VMShare\Router
python analysis\tools\build_crcneutral.py
```

Sinh ra:

* `analysis/out/block129_cipher_crcneutral.bin` — 131072 B, sha256
  `57ea8443687f1384cce135cb3b27296ad45f8bc4d3abef81a272efef05c3dbe4`
* `analysis/out/mtd8_rootfs_crcneutral.bin` — plaintext để kiểm tra offline

Kiểm tra:

```powershell
python analysis\tools\jffs2_crc_check.py analysis\out\mtd8_rootfs_crcneutral.bin
# checked=9555 ok=9555 bad=0

python analysis\tools\verify_offline_B.py     # kiểm tra AES + CRC toàn ảnh
```

### 7.3 Ghi flash (chỉ 1 erase block, KHÔNG ghi header)

Dùng `/dev/mtd0` (whole flash) + `MEMERASE`; **không** ghi qua `/dev/mtd8`
(trả `EIO`).

```powershell
python analysis\tools\flash_banks.py --jobs=blkA_neutral --go --fast
```

Script sẽ: push ELF writer qua telnet → erase 0x20000 tại `0x1A80000` →
ghi `block129_cipher_crcneutral.bin` → đọc lại verify 100%.

Với bank B tương ứng offset `0x3880000`.

### 7.4 Reboot & kiểm tra

```powershell
python analysis\tools\reboot_verify_B.py
```

---

## 8. Kết quả kiểm chứng trên máy thật

Sau reboot:

```
/proc/cmdline:
  console=ttyAMA0,115200n8 root=/dev/mtdblock8 ro rootfstype=jffs2 mem=256M;
  U-Boot V1.0.0 20240402171333 0x700000 0x0 0xaf 0xa3
  → vẫn bank A (0x700000), U-Boot chấp nhận

/proc/zte/verinfo/versionstates:
  currentverphyaddr : 0x00700000  curverheaderaddr : 0x01AA0000
  backverphyaddr    : 0x02500000  backverheaderaddr: 0x038A0000
  IsCurrentVersion  : 1           curverIsBad      : 0

/etc/inittab:
  ::sysinit:/etc/rc
  ::respawn:/sbin/getty ttyAMA0 115200
  ::ctrlaltdel:/bin/umount -a -r

  ::once:/bin/sh /usercfg/boot.sh      ← hook live

/usercfg/boot.log  (814 B, tạo lúc uptime 11.66 s):
  === boot hook ... ===
  uptime: 11.66 13.13
  id: uid=0(root) gid=0(root)
  --- mount ---
  ...
```

Như vậy: **hook chạy mỗi lần boot**, không cần sửa `bootargs`/Bootloader.

---

## 9. Rollback / an toàn

* Bank B được giữ **nguyên gốc** làm fallback. Nếu bank A hỏng, U-Boot tự
  chuyển sang B (đã chứng minh cơ chế fallback hoạt động).
* Khôi phục gốc bank B:

  ```powershell
  python analysis\tools\restore_B.py
  ```

* Khôi phục gốc bank A (block 129 + header):

  ```powershell
  python analysis\tools\flash_banks.py --jobs=A_blk_restore,A_hdr_restore --go --fast
  ```

* Ảnh gốc để đối chiếu: `dumps_programmer/new_dump.bin` (128 MB),
  `router_live/mtd8_rootfs.bin` (plaintext 17.039.360 B).

---

## 10. Hạn chế / lưu ý

1. **Header là bất biến.** Nếu sau này có tool upgrade ghi lại header với CRC
   mới, việc đó do chính firmware làm — không tự sửa header bằng tay.
2. **Đuôi rác 16 byte** ở cuối phân vùng là hệ quả của CRC-neutral. JFFS2 chấp
   nhận (dirty space). Rootfs mount `ro` nên không bị GC ghi đè. Nếu vì lý do
   nào đó rootfs bị mount `rw` và JFFS2 GC block 129, ciphertext sẽ đổi và
   `@0x48` không còn khớp → bank có thể bị U-Boot từ chối ở lần boot sau.
   Trong vận hành bình thường rootfs luôn `ro`, nên an toàn.
3. `/usercfg/boot.sh` nằm trên mtd4 (rw) → sửa nội dung **không cần flash lại
   rootfs**. Nếu factory reset xoá `/usercfg`, chỉ cần chép lại file.
   Script hiện dùng `>>` nên `boot.log` cộng dồn mỗi lần boot (~0.8 KB/lần);
   muốn chỉ giữ lần boot mới nhất thì đổi thành `>` — sửa trực tiếp trên
   `/usercfg`, không cần flash lại.
4. Không dùng `syn_version` (tự erase + copy bank kia) — rất nguy hiểm.
5. Không sửa `bootargs`/Bootloader.

---

## 11. File tham chiếu

| File | Nội dung |
|---|---|
| `analysis/tools/build_crcneutral.py` | sinh block129 + rootfs CRC-neutral, giải GF(2) |
| `analysis/tools/verify_offline_B.py` | kiểm tra AES/JFFS2/CRC toàn ảnh |
| `analysis/tools/flash_banks.py` | flash/erase/verify qua `/dev/mtd0` |
| `analysis/tools/restore_B.py` | khôi phục bank B nguyên gốc |
| `analysis/tools/reboot_verify_B.py` | reboot + kiểm tra hook/versionstates |
| `analysis/tools/final_check2.py` | đối chiếu raw ciphertext (`mtd0`) + plaintext (`mtd8`) sau boot |
| `analysis/tools/make_mtd_writer.py` | sinh ELF ARM32 ghi/erase MTD |
| `analysis/tools/jffs2_crc_check.py` | kiểm tra CRC node JFFS2 |
| `analysis/tools/dump_ram.py`, `parse_bootinfo.py` | đọc/parse `gs_ztebootinfo` |
| `analysis/out/block129_cipher_orig.bin` | block 129 ciphertext gốc |
| `analysis/out/block129_plain.bin` | block 129 plaintext có hook |
| `analysis/out/block129_cipher_crcneutral.bin` | **bản vá thành công** |
| `analysis/out/mtd8_rootfs_crcneutral.bin` | plaintext để kiểm tra offline |
| `analysis/out/hdrblockA_full.bin`, `hdrblockB_full.bin` | header block gốc |
| `analysis/out/ram_gs_ztebootinfo.bin` | dump RAM runtime |
| `analysis/notes/reboot_verify_B.txt` | log reboot xác nhận thành công |
