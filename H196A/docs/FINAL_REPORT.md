# H196A — báo cáo cuối cùng: dump NAND, unlock flash, boot hook

Ngày 2026-11-21. Router `192.168.33.1`, firmware `V9.0.0P5_MUL`, kernel `4.1.25`,
CPU ARMv7 rev1 (Features: `half fastmult edsp tls`, không VFP/NEON).
Credentials: telnet `admin` / `<password>`, web `admin` / `<web-password>`.

---

## 1. Yêu cầu & giới hạn

- Không tháo chip khỏi mạch để dùng programmer; muốn dump qua telnet.
- Router BusyBox 1.17.2 **không có** `dd`, `nc`, `nanddump`, `base64`, `head`, `tail`.
- `/tmp` là tmpfs 20 MB, `/var` 30 MB → không chứa được ảnh flash 128 MB.
- Telnet không truyền binary an toàn (IAC, CR/LF).

## 2. Phương pháp dump qua telnet (đã chạy thành công)

Tạo **ELF ARM32 tĩnh bằng Python** (không cần cross-compiler) chạy trong RAM router:

1. `open("/dev/mtd0", O_RDONLY)` (hoặc `/dev/mem`)
2. `socket(AF_INET, SOCK_STREAM, 0)` + `connect()` về PC
3. Đọc flash theo chunk → `write()` thẳng vào TCP socket

ELF được upload lên router bằng `wget` từ HTTP server nhỏ trên PC (`python -m http.server`).
Không ghi flash, không file trung gian.

### Kết quả

| File | Nội dung | Kích thước | SHA256 |
|---|---|---|---|
| `backups/router1/H196A_live_mtd0_main_1.bin` | 128 MB main | 134.217.728 | `676ac4301e31173a485ae8837c02932fcdd9e0f1fd89a6d555c90515a9c558f3` |
| `backups/router1/H196A_live_nand_full_1.bin` | 132 MB (2048+64/trang, có ECC) | 138.412.032 | `03ef857e63d1b022c3ec84fe3f01f077ee1c51a760990fe18150a4106831c2ba` |

- Tốc độ: 5,8 MB/s (main), 4,4 MB/s (cả OOB).
- OOB thật: 4.166.827 / 4.194.304 byte khác 0.
- Phần main tách từ ảnh 132 MB **khớp 100%** với ảnh 128 MB.
- Kernel uImage tại `0x700020` và `0x2000020`, dsz = 3.153.030 byte.

`dump_oob.elf` dùng `MEMREADOOB = 0xC00C4D04`
(`_IOWR('M',4,struct mtd_oob_buf)`; kernel 4.1 có `u32 start` → struct 12 byte).

### Bản đồ flash 128 MB

```
0x00000000..0x000A0000   Bootloader (U-Boot), header "128s" (live: 0x06000000 = 96M)
0x00100000               tag  (seri, model H196A_A03C)
0x00200000               wifi
0x00300000..0x00500000   usercfg + defcfg (2 MB + 2 MB)
0x00700000..0x01980000   firmware A: kernel1 + rootfs + version header
0x02000000..0x03280000   firmware B: kernel2 + rootfs + version header
0x03280000..0x07FFFFFF   ~79 MB trống (toàn FF)
```

Công cụ: `H196A\dump_server\make_dump_elf.py`, `recv_tcp.py`, `verify_elf.py`,
`run_elf2.py`, `flash_writer.py`, `make_mtd_write_elf.py`.

## 3. Thử U-Boot unlocked (rủi ro cao nhất)

- U-Boot đang chạy **byte-for-byte giống** `backups/firmware/H196A_c18_full_128m_flash.bin`.
- `backups/firmware/H196A_UBOOT_c18_unlocked.bin` chỉ khác **41 byte**:
  - 32 byte hash tại `0x202D4`
  - 3 con trỏ tại `0x5DED4`: `0x47F1D750/54/5C` (vùng toàn 0) → `0x47F02140/54/6C`.
- Đã flash vào `mtd1` bằng ELF ghi (`MEMERASE + write`), verify 41 byte khớp.
- Router **boot lại bình thường**, nhưng **không xuất hiện `mtd9`**.
  → Bảng phân vùng Linux không nằm ở 3 callback NAND đó.

## 4. Tìm AES key trong RAM

- Rootfs (`/dev/mtd8`) là view đã giải mã; raw tương ứng trong `mtd0@0xA20000` là ciphertext.
- Quét 128 MB flash **không thấy key**. Theo gợi ý của người dùng, quét **RAM vật lý**
  `0x40000000..` qua `/dev/mem` (dùng ELF reader ghi file rồi kéo về PC) → tìm thấy:

```
AES key (128-bit ECB):  H196Af9ce4ff764f   @ phys 0x405FF5F8
```

- Verify: `AES-ECB(key).decrypt(ciphertext)` → JFFS2 plaintext khớp 100%.

## 5. Boot hook trong `/etc/inittab`

- Cára rootfs decrypted dump (`backups/router1/H196A_live_mtd8_decrypted.bin`, 15.990.784 byte),
  scan JFFS2 node, tìm inode `etc/inittab` = 468, node cũ @`0x4807C0` ver=1.
- Tạo node mới ver=2, nối thêm dòng:

```
::once:/bin/sh /defcfg/boot.sh
```

- Ghi node vào vùng FF tại `0xF268F4`, đóng gói thành block 121 (`0xF20000..0xF40000`),
  mã hoá AES-128-ECB bằng key trên, ghi ciphertext qua `/dev/mtd8` ở offset `0xF20000`
  (tức flash vật lý `0x1940000`).
- Verify qua `/dev/mtd8`: thấy rõ `:once:/bin/sh /d` ... `efcfg/boot.sh`.
- **Hook vẫn được giữ lại** theo yêu cầu. Lưu ý: `/etc/inittab` đang mount cũ sẽ chỉ
  hiện dòng mới sau lần reboot tiếp theo.

## 6. Thí nghiệm patch `mtd4` → đã hoàn tác

- `mtd_idr` @ `0xC060E600`; radix node @ `0x4686A9E0`; slot[4] → `mtd_info` `0xC6905000`.
- Cấu trúc (kernel 4.1): `size @+0x08`, `erasesize @+0x10`, `writesize @+0x14`,
  `name @+0x38`, `index @+0x3C`, `mtd_part.offset @+0x258`.
- Đã thử đổi `mtd4`: size `0x00200000→0x04000000`, offset `0x00300000→0x04800000`
  → `/proc/mtd` hiện 64 MB, dùng được qua `/dev/mtd4`.
- **Đã trả lại nguyên trạng** theo yêu cầu (lo ngại ảnh hưởng cấu hình người dùng):
  `/proc/mtd` lại là `mtd4: 00200000 "usercfg"`, `/usercfg` mount lại và còn đủ
  `db_user_cfg.xml`, `db_backup_cfg.xml`, `SecLog`, ...
- Kết luận: không hijack phân vùng cấu hình nữa.

## 7. Cloudflared — đã thử và đã xoá bỏ

- Binary `cloudflared.upx` (GOARM=5, 6.080.968 B) được ghi vào flash `0x04800000`
  qua `/dev/mtd4` lúc còn patch, loader `cf_read.elf` chép ra `/tmp/cf`.
- **Không chạy được**: ELF có LOAD segment BSS ~64 MB (`MemSiz 0x3D4CCA0`),
  trong khi router chỉ còn `MemAvailable ≈ 44 MB` → `Segmentation fault`
  (cả bản UPX lẫn bản thường).
- Theo yêu cầu: đã **xoá toàn bộ**:
  -Erase vùng `0x04800000..0x0485FFFF` (0x5E0000 = 47 block) về `FF`.
  - `/defcfg/boot.sh` được thay bằng bản **không còn entry cloudflared**, chỉ ghi log:
    ```
    #!/bin/sh
    # Boot hook van duoc giu lai ...
    echo boot_hook_active > /defcfg/boot.log
    ```
  - Đã xoá `/defcfg/cf_read.elf`, `cf_read2.elf`, `mtd4_patch.elf`, `boot.log` cũ,
    và các file `/tmp/cf*`, ELF tạm.
- Verify: `hexdump /dev/mtd0@0x04800000` = toàn `FF`; `/defcfg` sạch.

## 8. Trạng thái cuối cùng

| Thành phần | Trạng thái |
|---|---|
| Router | Boot bình thường, U-Boot unlocked đã flash (41-byte patch) |
| `mtd1` Bootloader | bản unlocked, verify đúng |
| `mtd4` usercfg | **nguyên trạng** 2 MB, dữ liệu người dùng nguyên vẹn |
| Rootfs block 121 | có node inittab mới (hook được giữ) |
| `/defcfg/boot.sh` | hiện chỉ ghi log, **không còn cloudflared** |
| Vùng `0x04800000` | đã erase về FF |
| `/etc/inittab` (đang mount) | vẫn bản cũ; dòng hook xuất hiện sau reboot |
| HTTP server / file tạm | đã tắt / đã dọn |

## 9. Backup & file quan trọng

```
Z:\VMShare\Router\H196A\
  backups/router1/H196A_live_nand_full_1.bin              dump NAND 132 MB (cả OOB)
  backups/router1/H196A_live_mtd0_main_1.bin              dump main 128 MB
  backups/router1/H196A_live_mtd8_decrypted.bin         rootfs đã giải mã (trước vá)
  H196A_live_mtd8_inittab_patched.bin   rootfs đã vá hook (trước khi xoá cloudflared)
  backups/firmware/H196A_P1N6_main128.bin / ...oob4m.bin dump cũ đã tách OOB
  backups/firmware/H196A_UBOOT_c18_unlocked.bin          U-Boot unlocked
  dump_via_telnet.md                    hướng dẫn dump
  unlock_space_analysis.md              phân tích phương án mở khoá
  FINAL_REPORT.md                       tài liệu này
  dump_server\                          toàn bộ ELF/script dùng trong quá trình
```

## 10. Bài học

- `/dev/mem` cho phép đọc/ghi RAM kernel trên máy này → tìm được AES key dù không có trong flash.
- `/dev/mtd8` **ghi thô**: muốn ghi rootfs phải tự mã hoá AES-ECB và ghi ciphertext.
- `/tmp` 20 MB dễ đầy → wget tạo file 0 byte; phải dọn trước khi upload ELF lớn.
- Marker trong telnet phải tạo lúc runtime (`echo __OK_$(echo AB)`) nếu không sẽ khớp với dòng echo của chính lệnh.
- RAM ~44 MB là giới hạn cứng cho cloudflared hiện tại; cần build tối giản hoặc thêm RAM nếu muốn dùng sau này.
