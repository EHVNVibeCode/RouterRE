# Router 1 — H196A (`192.168.33.1`)

Đây là **router số 1**. Mọi thứ nằm trong thư mục `H196A\`; backup gốc của router 2 được giữ riêng trong `backups\router2\`.

## Thông tin truy cập
- Router: `192.168.33.1`, PC: `192.168.33.2`
- Telnet: `admin` / `<password>`
- Web: `admin` / `<web-password>`
- Firmware `4.1.25`, `uname: Linux H196A V9 4.1.25 ... armv7l`

## Trạng thái hiện tại
- Đang boot **bank A** (`0x00700000`, header `0x01960000`, rootfs @ `0xA20000`).
- Cả 2 bank đã patch kernel v5 + rootfs hook; CRC kernel `2f886353`, rootfs `e65463ec` đều hợp lệ.
- Phân vùng `mtd9 storage` @ `0x3280000`, size `0x4D80000`; mount rw tại `/mnt/storage`; vùng này vẫn nguyên `FF`.
- `/defcfg/boot.sh` = hook `boot_hook_active` + mount storage. U-Boot giữ nguyên stock.

## Cấu trúc thư mục (kiểu HV3601P)

| Thư mục | Nội dung |
|---|---|
| `backups\router1\` | Backup stock đầu tiên (`H196A_live_mtd0_main_1.bin`), backup cuối (`H196A_FINAL_bankA.bin`), dump NAND đầy đủ, rootfs đã giải mã |
| `backups\router2\` | **Backup gốc router 2** (`H196A_55_mtd0_main.bin`) — giữ riêng, có README riêng |
| `backups\firmware\` | Firmware/dump gốc (V9 P1N6, P1N6 main+OOB, c18, U-Boot unlocked) |
| `dump_server\` | Bộ script + artifact dùng để patch/deploy/dump/verify (xem `dump_server\README.md`) |
| `analysis\` | Script phân tích offline: CRC, DTB, disasm U-Boot, giải mã config, so sánh dump |
| `recon\` | Script recon qua telnet + log trong `recon\logs\` |
| `configs\` | File cấu hình (`config*.bin/.xml`, `default_config.bin`) |
| `docs\` | Báo cáo: `CLEANUP_REPORT.md`, `FINAL_REPORT.md`, `dump_via_telnet.md`, ... |
| `upgrade_tools\` | Tool/hướng dẫn nâng cấp firmware cũ (từ "Upgrade Brazill") |

## Backup quan trọng (KHÔNG XÓA)
| File | SHA-256 | Ghi chú |
|---|---|---|
| `backups\router1\H196A_live_mtd0_main_1.bin` | `676ac4301e31173a485ae8837c02932fcdd9e0f1fd89a6d555c90515a9c558f3` | Stock đầu tiên, trước mọi cài cắm |
| `backups\router1\H196A_FINAL_bankA.bin` | `5c5457745ce64c2fe9539327b64b9c5280ce55fd18437ee56f6c2a5508f9e347` | Backup cuối, đang ở bank A |
| `backups\router2\H196A_55_mtd0_main.bin` | `49952ebd025fe8416ab4c493b965bc9c53e52cd0ebf396b9b1c5174bf225c93d` | Backup gốc router 2 (stock) |

Chi tiết: `docs\CLEANUP_REPORT.md`.

> Các script dùng đường dẫn tuyệt đối tới `Z:\VMShare\Router\H196A\...`, nên **không đổi tên thư mục `H196A`**. Đường dẫn tới backup trong script đã được cập nhật theo cấu trúc mới.
