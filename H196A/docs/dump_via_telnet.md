# Dump NAND flash H196A qua telnet (không cần programmer)

Ngày 2026-11-21. Đã thực hiện thành công trên `192.168.33.1` (root telnet).

---

## 1. Vấn đề

- Không thể tháo chip khỏi mạch để dump bằng programmer.
- Trên router **không có** `dd`, `nc`, `nanddump`, `base64`, `xxd`, `head`, `tail`.
- BusyBox 1.17.2 có: `cat`, `hexdump`, `wget`, `tftp`, `chmod`.
- `/tmp` chỉ là tmpfs 20 MB → **không thể chứa ảnh flash 128 MB** để rồi tftp ra.
- Telnet không truyền nhị phân an toàn (IAC negotiation, CR/LF).

## 2. Giải pháp

Dùng một **ELF ARM32 tĩnh, tự viết bằng Python** (không cần cross-compiler) chạy ngay trong RAM router:

1. `open("/dev/mtd0", O_RDONLY)`
2. `socket(AF_INET, SOCK_STREAM, 0)` + `connect()` về PC
3. Đọc flash theo chunk và `write()` thẳng vào socket → PC ghi ra file

Upload ELF lên router bằng `wget` qua HTTP server nhỏ trên PC (chỉ vài chục KB).
Không cần ghi flash, không cần file trung gian, không đụng U-Boot/kernel.

### Hai chế độ

| ELF | Kết quả | Kích thước | Tốc độ đo được |
|---|---|---|---|
| `dump_main.elf` | 128 MB vùng main (`/dev/mtd0`) | 134.217.728 B (0x08000000) | 5.8 MB/s, 22 s |
| `dump_oob.elf` | 132 MB Xen kẽ 2048 main + 64 OOB mỗi trang | 138.412.032 B (0x84000000) | 4.4 MB/s, 30 s |

`dump_oob.elf` dùng ioctl `MEMREADOOB = 0xC00C4D04`
(`_IOWR('M', 4, struct mtd_oob_buf)`, kernel 4.1 có `u32 start` → struct 12 byte).

---

## 3. Kết quả thu được

```
Z:\VMShare\Router\H196A\backups/router1/H196A_live_mtd0_main_1.bin    134.217.728 B
  SHA256 676ac4301e31173a485ae8837c02932fcdd9e0f1fd89a6d555c90515a9c558f3

Z:\VMShare\Router\H196A\backups/router1/H196A_live_nand_full_1.bin    138.412.032 B
  SHA256 03ef857e63d1b022c3ec84fe3f01f077ee1c51a760990fe18150a4106831c2ba
```

Kiểm chứng:
- Phần main tách từ `backups/router1/H196A_live_nand_full_1.bin` **khớp 100%** với `backups/router1/H196A_live_mtd0_main_1.bin`.
- OOB có ECC thật: 4.166.827 / 4.194.304 byte khác 0 (99,3%).
- Firmware nhận diện đúng: `V9.0.0P5_MUL`, header `128s / 0x06000000`,
  kernel uImage tại `0x700020` và `0x2000020` (dsz = 3.153.030).
- Bản đồ dữ liệu: `0x00000000..0x01980000` và `0x02000000..0x03280000`,
  phần còn lại đến `0x08000000` là `FF`.

---

## 4. Cách lặp lại

### Trên PC (PowerShell, trong thư mục `H196A\dump_server`)

```powershell
# 1. Tao ELF (dia chi PC la 192.168.33.2, cong nhan 9000 / 9001)
python make_dump_elf.py dump_main.elf 192.168.33.2 9000 main
python make_dump_elf.py dump_oob.elf  192.168.33.2 9001 oob

# 2. Bat HTTP server de router wget ELF
python -m http.server 8000 --bind 0.0.0.0 --directory .

# 3. Bat receiver (mo cua so khac)
python recv_tcp.py ..\backups/router1/H196A_live_mtd0_main_1.bin 9000 0x08000000
python recv_tcp.py ..\backups/router1/H196A_live_nand_full_1.bin 9001 0x08400000
```

### Trên router (telnet `admin` / `<password>`)

```sh
wget -O /tmp/dm.elf http://192.168.33.2:8000/dump_main.elf
chmod +x /tmp/dm.elf
/tmp/dm.elf
echo $?          # 0 = thanh cong

wget -O /tmp/do.elf http://192.168.33.2:8000/dump_oob.elf
chmod +x /tmp/do.elf
/tmp/do.elf
echo $?          # 0 = thanh cong

rm -f /tmp/dm.elf /tmp/do.elf
```

ELF tự connect tới IP/port được **hardcode lúc sinh** → không cần truyền tham số.
Đổi IP/port bằng cách gọi lại `make_dump_elf.py` với giá trị khác.

---

## 5. File trong `H196A\dump_server\`

| File | Mục đích |
|---|---|
| `make_dump_elf.py` | Sinh ELF dump (chế độ `main` hoặc `oob`) |
| `recv_tcp.py` | Nhận dữ liệu TCP, ghi file, báo tiến độ |
| `verify_elf.py` | Disassemble ELF bằng capstone để kiểm tra mã máy |
| `make_diag_elf.py`, `diag_run.py` | ELF chẩn đoán syscall (exit code = kết quả) |
| `run_elf.py`, `run_elf2.py` | Chạy ELF qua telnet và đọc exit code |
| `dump_main.elf`, `dump_oob.elf` | ELF đã sinh (hardcode 192.168.33.2:9000/9001) |

---

## 6. Lưu ý / giới hạn

- `/dev/mtd0` là char device của MTD: đọc theo offset vật lý, **không tự bỏ qua bad block**.
  Nếu chip có bad block, ảnh main sẽ có lỗ hổng; OOB vẫn cho phép kiểm tra ECC/bad-block marker.
- Vùng rootfs (`/dev/mtd8`) trên máy này là **view đã giải mã** của `patch.ko`;
  ảnh `/dev/mtd0` tương ứng là ciphertext. Dump raw vẫn dùng được để backup/restore ở mức flash.
- ELF dùng syscall ARM EABI: `open=5, read=3, write=4, close=6, exit=1, socket=281, connect=283, ioctl=54`.
  Nếu chạy trên firmware/kernel khác, cần kiểm tra lại bảng syscall.
- Không có thao tác ghi flash nào; chỉ upload file tạm vào `/tmp` (tmpfs) và đã xóa sau khi xong.
