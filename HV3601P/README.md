# HV3601P V9.2 (4 râu) — cấu trúc thư mục

Cập nhật: 2026-11-07

## Cây thư mục

```
Z:\VMShare\Router\
├─ router_live\                 Dump đọc qua telnet từ máy đang chạy (/dev/mtdN)
│  ├─ mtd1..mtd11 *.bin(+.gz)   11 phân vùng, data-only
│  ├─ mtd8_rootfs.bin           >>> ROOTFS PLAINTEXT GỐC (JFFS2, 17.039.360 B)
│  ├─ manifest.txt              sha256 từng phân vùng
│  └─ proc_all.txt, proc_config.gz, recon.txt, listing_*.txt
│
├─ dumps_programmer\            Chip đọc bằng programmer — ĐÚNG máy của bạn
│  ├─ new_dump.bin              128 MB data-only (dump mới nhất, 2026-11-07)
│  ├─ hv3601p backup.bin        138.412.032 B (có spare/OOB)
│  └─ T48 HV3601P_V9_2_0P4_VN1_Pass ZTEGQ8E17924.BIN   (có spare/OOB)
│
├─ dumps_v92_ban_khac\          Cùng V9.2 nhưng rootfs/firmware KHÁC (chỉ tham khảo)
│  ├─ HV3601P_V9_2_0P3_VN1.bin  bản stock P3
│  ├─ HV3601P_ZTEGQ5H35125.BIN  bản stock máy khác
│  └─ HV3601P_V9_2_0P3_VN1_mod.bin   bản mod đã thử (không boot)
│
├─ analysis\                    Tool + kết quả build (giữ nguyên)
│  ├─ tools\                    jffs2_pack.py, jffs2_lint.py, nand_spare.py,
│  │                            build_patched_flash.py, aes_key_scan.py, ...
│  ├─ out\                      mtd8_rootfs_repack.bin, full_flash_repack.bin,
│  │                            mtd8_rootfs_patched.bin, full_flash_patched.bin,
│  │                            usercfg_boot.sh, _verify_orig, _verify_repack
│  └─ notes\
│     ├─ jffs2_repack_vi.md         tài liệu repack toàn bộ
│     └─ mtd8_inplace_patch_vi.md   >>> PHƯƠNG PHÁP ĐÃ THÀNH CÔNG (CRC-neutral)
│
├─ final\                       >>> BỘ TRIỂN KHAI CHO ROUTER MỚI (self-contained)
│  ├─ README.md                 runbook: dry-run -> ghi -> reboot
│  ├─ MANIFEST.sha256           sha256 toàn bộ file
│  ├─ payload\                  bản vá + bản gốc + header + boot.sh
│  ├─ tools\                    flash_hook.py, verify_state.py, regen_crcneutral.py
│  └─ docs\                     mtd8_inplace_patch_vi.md
│
├─ configs\                     File cấu hình V9.2 (không phải flash)
├─ docs\                        Video tham khảo
└─ README.md
```

## Nguồn để build

- Rootfs plaintext duy nhất: `router_live\mtd8_rootfs.bin`
  - sha256 `986fbe101aa484db52a3bb40acfb2f7ecfc2d5677cf45d086341b9724157124c`
  - Cây giải nén để xem/sửa: `analysis\out\_verify_orig\`
- 3 dump trong `dumps_programmer\` có **cùng rootfs** với máy bạn, nhưng mtd8 ở
  trạng thái nghỉ là **AES-ECB** (không phải JFFS2 plaintext).

## Trạng thái

**✅ ĐÃ VÁ THÀNH CÔNG TRÊN MÁY THẬT (2026-11-07).**

* Router boot đúng bank A (`0x700000`), U-Boot chấp nhận bank đã vá.
* `/etc/inittab` trên thiết bị có hook `::once:/bin/sh /usercfg/boot.sh`.
* `/usercfg/boot.log` được tạo mỗi lần boot (uptime ~11 s).
* Phương pháp: **CRC-neutral in-place patch** — thêm node JFFS2 vào vùng trống
  block 129, mã hoá AES-ECB, chỉnh 4 byte ciphertext cuối để CRC toàn rootfs
  giữ nguyên `0x5B3F945D`, **không sửa version header**.
* Chỉ ghi 1 erase block 128 KB qua `/dev/mtd0` + `MEMERASE`.
* Bank B được giữ **nguyên gốc** làm fallback (U-Boot tự chuyển bank khi cần).

Chi tiết đầy đủ: `analysis\notes\mtd8_inplace_patch_vi.md`.

### Đã giải mã được rootfs trong dump programmer

* AES key `HV3601P9ad923b86`, AES-128-ECB, áp từ offset 0 của từng phân vùng
  (kernel/rootfs). Key nằm trong kernel tại symbol `zte_token`.
* Vì vậy có thể vá trực tiếp `dumps_programmer\new_dump.bin` mà không cần
  rootfs plaintext.
* `mtd1` (U-Boot) **không** giải bằng key này (cơ chế mã hoá khác).

### Artifact chính

| File | Mô tả |
|---|---|
| `analysis\out\block129_cipher_crcneutral.bin` | Block 129 ciphertext bản vá thành công |
| `analysis\out\mtd8_rootfs_crcneutral.bin` | Rootfs plaintext để kiểm tra offline |
| `analysis\out\block129_cipher_orig.bin` | Block 129 gốc (rollback) |
| `analysis\out\hdrblockA_full.bin`, `hdrblockB_full.bin` | Header block gốc (rollback) |
| `analysis\out\mtd8_rootfs_repack.bin`, `full_flash_repack.bin` | Image repack toàn bộ (dự phòng) |

## Đã xoá (2026-11-07)

| File | Lý do |
|---|---|
| `HV3601P_V9_2_0P3_VN1_Pass 12345678.bin` | trùng byte với `HV3601P_V9_2_0P3_VN1.bin` |
| `T48 HV3601P_V9_2_0P3_VN1_Pass 12345678.BIN` | trùng byte với bản P3 ở trên |
| `HV3601P_ZTEGQ5H35125.BIN.data` | trùng byte với `HV3601P_ZTEGQ5H35125.BIN` |
| `HV3601P_V93_P1.BIN` | model khác (V9.3) |
| `hv3601v93_ZTEG12345678.BIN` | model khác (V9.3), size lạ 140.509.184 B |
| `hv3601v93_ZTEG12345678.BIN.d2144` | model khác (V9.3) |
| `FW_H3601P_Brazill_P3.bin` | file upgrade model khác |
| `fw_vtel_hv3601p_v9.3p2.bin` | file upgrade model khác |
| `config_H196A_open_telnet.bin` | thiết bị khác (H196A) |
| `config_h196a_xoa_vtel_an_netsphere_admin_admin.bin` | thiết bị khác (H196A) |

Thư mục `new_dump\` đã gộp vào `dumps_programmer\new_dump.bin`.
