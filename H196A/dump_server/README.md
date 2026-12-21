# dump_server — script router 1 (H196A)

Các script `.py` được nhóm theo mục đích. Tất cả dùng **đường dẫn tuyệt đối** tới `Z:\VMShare\Router\H196A\dump_server`, nên chạy được từ thư mục gốc `dump_server` (`python <thu-muc>\<script>.py`).

## Cấu trúc

| Thư mục | Số file | Nội dung |
|---|---|---|
| `analysis/` | 50 | Phân tích binary/ảnh, tìm partition array, CRC, AES key, disasm, recon qua telnet (chỉ đọc) |
| `flash_patch/` | 42 | Sinh ảnh patch, deploy/ghi flash, chuyển bank, cài hook, khôi phục header |
| `dump/` | 13 | Dump flash/RAM về PC qua ELF + TCP |
| `verify/` | 27 | Kiểm tra sau reboot: bank đang boot, mtd9, boot.log, mount, CRC |
| `diag/` | 24 | Diagnostic, dọn dẹp, thử nghiệm (cloudflared, mount, ELF runner) |

## Giữ ở gốc `dump_server/` (không dời)
- `make_dump_elf.py`, `make_mtd_write_elf.py` — module dùng chung, được import qua `sys.path.insert(0, HERE)`.
- `recv_tcp.py` — nhận dump TCP, được gọi qua `subprocess` với `cwd=HERE`.
- Artifact: `mtd6_new_v5.bin`, `kernel_decompressed.bin`, `rootfs_hook_crcneutral.bin`, `ubenv_orig.bin`, `uboot_stock.bin`, `uboot_unlocked.bin`.
- `boot.sh`, `boot.sh.orig`, `boot_nocf.sh`.

## Bộ dùng lại cho router 2
| Việc | Script (đường dẫn mới) |
|---|---|
| Sinh kernel v5 | `flash_patch\make_kernel_part_patch_v5.py` |
| Sinh block hook CRC-neutral | `flash_patch\make_crc_neutral.py` |
| Ghi ELF ra flash | `make_mtd_write_elf.py` (gốc) |
| Đọc/dump ELF | `dump\dump_final_bankA.py`, `make_dump_elf.py` (gốc) |
| Nhận dump | `recv_tcp.py` (gốc) |
| Deploy kernel | `flash_patch\deploy_kernel_v5.py` |
| Cài hook inittab | `flash_patch\install_hook_bankA.py` |
| Cài mount storage vào boot.sh | `flash_patch\install_storage_mount_bootsh.py` |
| Verify sau reboot | `verify\reboot_verify_bankA_final.py` |
| Ép đổi bank | `flash_patch\invalidate_bankA.py` / `invalidate_bankB.py` + `flash_patch\restore_header*.py` |

Backup gốc router 2: `Z:\VMShare\Router\H196A\backups\router2\H196A_55_mtd0_main.bin`
(3 script có nhắc tới backup này đã được sửa đường dẫn: `analysis\compare_after_repair.py`, `verify\verify_new_dump.py`, `dump\dump_segments.py`).
