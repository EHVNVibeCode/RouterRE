# Router 1 (H196A) — trạng thái cuối & dọn dẹp (13/12/2026)

> Đây là **router số 1** (`192.168.33.1`). Backup gốc của router 2 (`192.168.55.1`) nằm riêng tại `backups\router2\` bên trong thư mục `H196A`. Cấu trúc script xem `dump_server\README.md`, tổng quan xem `README_ROUTER1.md`.

## Router đang chạy
- Bank A: `curverBootStartPhyAddr = 0x00700000`, header `0x01960000`, rootfs `/dev/mtdblock8` @ `0xA20000`.
- Cả 2 bank đều hợp lệ: kernel CRC `2f886353`, rootfs CRC `e65463ec`.
- Kernel A và B đều là ảnh v5 (thêm phân vùng `mtd9 storage` @ `0x3280000`, size `0x4D80000`).
- Rootfs A và B đều có hook `::once:/bin/sh /defcfg/boot.sh` trong `etc/inittab`.
- Hook chạy: `/defcfg/boot.log` = `boot_hook_active` + `storage_mounted`.
- `/dev/mtdblock9` mount rw tại `/mnt/storage` (JFFS2); vùng `storage` vẫn nguyên `FF`.
- Env: `versioninfo=... 0x700000 0x0 0xaf 0x00` (tự cập nhật theo bank đang boot).

## Backup giữ lại
| File | SHA-256 | Ghi chú |
|---|---|---|
| `backups/router1/H196A_live_mtd0_main_1.bin` | `676ac4301e31173a485ae8837c02932fcdd9e0f1fd89a6d555c90515a9c558f3` | **Backup stock đầu tiên, trước mọi cài cắm** — KHÔNG XÓA |
| `backups/router1/H196A_FINAL_bankA.bin` | `5c5457745ce64c2fe9539327b64b9c5280ce55fd18437ee56f6c2a5508f9e347` | Backup cuối cùng, cả 2 bank đã patch, đang ở bank A |
| `backups/router2/H196A_55_mtd0_main.bin` | `49952ebd025fe8416ab4c493b965bc9c53e52cd0ebf396b9b1c5174bf225c93d` | Backup stock router thứ 2 (192.168.55.1) |
| `backups/router1/H196A_live_nand_full_1.bin` | — | Dump NAND đầy đủ kèm OOB (tài liệu gốc) |
| `backups\firmware\H196A_V9_...CLOUD.BIN`, `backups\firmware\H196A_P1N6_*`, `backups\firmware\H196A_c18_full_128m_flash.bin` | — | Firmware/dump gốc để đối chiếu |

## Artifact tái sử dụng cho router thứ 2 (`dump_server/`)
Các script đã được nhóm vào `analysis/`, `flash_patch/`, `dump/`, `verify/`, `diag/`; xem bảng đường dẫn mới trong `dump_server\README.md`. Ba module dùng chung (`make_dump_elf.py`, `make_mtd_write_elf.py`, `recv_tcp.py`) vẫn ở gốc `dump_server/`.
- `mtd6_new_v5.bin` — kernel đã patch phân vùng storage.
- `rootfs_hook_crcneutral.bin` — block rootfs chứa hook inittab, CRC-neutral.
- `kernel_decompressed.bin` — input cho `make_kernel_part_patch_v5.py`.
- `make_kernel_part_patch_v5.py`, `make_crc_neutral.py`, `make_mtd_write_elf.py`, `make_dump_elf.py`, `recv_tcp.py` — bộ sinh ảnh/ELF.
- `deploy_kernel_v5.py`, `install_hook_bankA.py`, `install_storage_mount_bootsh.py`, `dump_final_bankA.py`, `reboot_verify_bankA_final.py`.
- `boot.sh` — script có lệnh mount `/dev/mtdblock9` → `/mnt/storage`.

## Cơ chế chuyển bank (đã xác minh thực tế)
- Ghi env `versioninfo` sang `0x2000000` **không** đổi bank được; firmware tự ghi ngược env theo bank nó boot.
- Cách hoạt động: zero 4 byte **CRC kernel trong header** (`+0x3C`) của bank đang dùng:
  - Bank A header `0x1960000` → field `0x196003C`.
  - Bank B header `0x3260000` → field `0x326003C`.
- Reboot → U-Boot bỏ bank đó, boot bank kia. Sau khi boot, khôi phục lại block header 128 KB từ bản backup tương ứng.
- Zero CRC header tại `+0x1FC` **không có tác dụng** (đã thử).

## Dọn dẹp đã làm
- Xóa các backup trung gian: `H196A_old_*.bin`, `H196A_bankB_patched.bin`, `H196A_both_banks_final.bin`, `H196A_live_mtd8_inittab_patched.bin`.
- Xóa toàn bộ ELF build tạm, segment dump (`bpb*`, `fab*`, `fbb*`, `hbk*`, `mtb*`, `v5b*`, `rold*`), file readback, kernel/rootfs trung gian, cloudflared và file tạm khác (~2,3 GB trong `dump_server/`).
- Giữ toàn bộ script `.py` (nhỏ, cần cho router thứ 2) và báo cáo.
- HTTP server đã tắt, không còn listener trên cổng 8000.
