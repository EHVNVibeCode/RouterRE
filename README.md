# Router research workspace

Kho lưu trữ code & tài liệu cho 3 thiết bị ZTE/Viettel đang nghiên cứu. Cây thư mục
gốc giữ nguyên để các script chạy trực tiếp từ `Z:\VMShare\Router\...`.

| Thư mục | Thiết bị | Trạng thái |
|---|---|---|
| [`H196A/`](H196A/README_ROUTER1.md) | ZTE H196A — router 1 (`192.168.33.1`) | Đã patch kernel v5 + rootfs hook, mount storage trên `mtd9` |
| [`HV3601P/`](HV3601P/README.md) | ZTE HV3601P V9.2 (`4` râu) | Đã triển khai CRC-neutral in-place patch, boot bank A |
| [`vG-421WD/`](vG-421WD/README.md) | Viettel vG-421WD (`192.168.2.254`) | Đã lấy lại ~138 MB NAND bằng module kernel runtime |

Hotline liên quan: [`All command ZTE.txt`](All%20command%20ZTE.txt),
[`decode_config.py`](decode_config.py), [`encode_config.py`](encode_config.py).

## Nội dung được đưa vào repo

Repo này **chỉ chứa source code, script và tài liệu** (`.md/.txt/.py/.sh/.c/.h/.ps1`).
Các nội dung sau có trên máy nhưng **bị loại bỏ bởi `.gitignore`** do dung lượng lớn
(~3,8 GB) hoặc chứa dữ liệu riêng:

- Dump NAND/firmware `*.bin`, ảnh đã patch, ảnh disk `*.7z/*.zip/*.gz`, file `.ko/.so`.
- Cây rootfs/firmware đã giải nén (`*.extracted/`, `squashfs-root/`, `jffs2-root/`,
  `out/`, `build/`, `partitions/`, ...).
- Config thực của router (`config*.bin`, `config*.xml`, `configs/`) và log recon.
- Ảnh/video hướng dẫn, `__pycache__/`, file tạm.

Muốn làm việc với dump/firmware, dùng bản trên máy cục bộ — repo chỉ lưu cách tái tạo.

## Submodule

Hai repo con đã có sẵn trên GitHub nên được liên kết làm submodule, không nhân bản
lịch sử vào repo cha:

| Đường dẫn | Remote |
|---|---|
| `vG-421WD/unlock-421wd/` | https://github.com/EHVNArchive/unlock-421wd.git |
| `zte-config-utility-viettel/` | https://github.com/ElectroHeavenVN/zte-config-utility-viettel.git |

Sau khi clone: `git submodule update --init --recursive`.

## Thông tin nhạy cảm

Mật khẩu router trong README và script đã được thay bằng placeholder
(`<password>`, `<telnet-password>`, `<web-password>`, `<wifi-password>`).
Điền giá trị thực từ thiết bị của bạn khi chạy script; không commit lại mật khẩu.

## Ghi chú đường dẫn

Nhiều script dùng đường dẫn tuyệt đối `Z:\VMShare\Router\...`, nên giữ nguyên tên
thư mục `H196A`, `HV3601P`, `vG-421WD` khi clone về máy.
