# H196A dự phòng — dump flash (2026-11-24)

## Thông tin
- Địa chỉ: `192.168.55.1` (PC dùng `192.168.55.2`)
- Telnet: `admin` / `<password>` (root)
- Firmware: `Linux H196A V9 4.1.25 #2 SMP Wed Mar 20 09:22:42 CST 2024 armv7l`
- Bảng phân vùng giống hệt con cũ: `mtd0..mtd8` (tổng 128 MB)

## File backup
- `Z:\VMShare\Router\H196A\backups/router2/H196A_55_mtd0_main.bin`
- Kích thước: `134217728` byte (`0x08000000`, toàn bộ vùng main của NAND)
- SHA-256: `49952ebd025fe8416ab4c493b965bc9c53e52cd0ebf396b9b1c5174bf225c93d`

## Kiểm tra
- uImage A @`0x700020` và B @`0x2000020`: magic `27051956`, dsz `0x301C86`,
  dcrc `f7204e74` (khớp dữ liệu thực tế), tên `Linux Kernel Image`.
- DTB còn nguyên tại `0x700a00`, `0xa00360`, `0x2300360`.
- Trường CRC version header @`0x196003C = 2F886353`, @`0x1960048 = E65463EC`
  — giống hệt backup con cũ → cùng phiên bản firmware.
- Khác backup con cũ ~1,78 triệu byte, tập trung ở tag/serial (`0x100000`),
  wifi/config (`0x220000`), usercfg/defcfg và vùng trống `0x320000..0x45FFFF`
  (con dự phòng có dữ liệu cũ ở vùng trống này).

## Phương pháp
Dump theo 8 đoạn 16 MB bằng ELF ARM32 tĩnh đọc `/dev/mtd0` qua `lseek()` rồi
stream TCP về PC. Lý do chia đoạn: stream một lần 128 MB bị đứt ngẫu nhiên
(lần 1 dừng ở 21 MB, lần 2 ở 51 MB) do kết nối Wi-Fi. Script:
`dump_server/dump_segments.py`, `dump_server/make_seg_elf.py`.

## Giới hạn
Chưa dump vùng OOB (132 MB kèm spare). Vùng main 128 MB ở trên là đủ để
khôi phục bằng programmer hoặc ghi lại qua firmware; ECC/OOB sẽ được tạo lại
khi ghi. Có thể bổ sung OOB sau nếu cần.
