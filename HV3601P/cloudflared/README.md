# cloudflared cho HV3601P (ZTE ZX279128S, ARMv7)

Build `cloudflared` (Cloudflare Tunnel) chạy trên router, **bằng GitHub Actions** —
không cần cài Go/SDK/toolchain gì trên máy. Đã build thử và kiểm tra binary ngay
trên máy này (bảng cuối file).

```
cloudflared/
├─ .github/workflows/build-cloudflared.yml   workflow build + verify + release
├─ scripts/build-local.ps1                   build tại chỗ (nếu cần, dùng Go sẵn có)
├─ scripts/cloudflared-ctl.sh                start/stop/status cho BusyBox
└─ README.md
```

---

## 1. Vì sao cấu hình build phải như vậy

| Ràng buộc của router | Hệ quả cho build |
|---|---|
| Kernel `4.1.25`, **`CONFIG_VFP=n`** (không bật FPU) | **`GOARM=5`** (soft-float). `GOARM=7` sinh lệnh VFP → `Illegal instruction`, exit 132. Đã chứng minh bằng test C hard-float trên máy thật |
| Rootfs là uClibc 0.9.33.2, không có dev lib | **`CGO_ENABLED=0`** → pure Go, **static**, không cần libc của router |
| `/tmp` là tmpfs **20 MB** | Binary ~24.6 MB **không chạy được từ `/tmp`** → phải đặt ở `/mnt/other` (jffs2 rw, 43 MB trống) |
| CPU Cortex-A9 2 nhân, không NEON/VFP | AES-GCM/QUIC chạy bằng phần mềm → throughput thấp; nếu chậm dùng `--protocol http2` |

`go build` với `GOARM=5` **không** ghi bit ABI float vào header ELF (Go luôn để
`e_flags=0x05000002`), nên không thể kiểm tra soft-float bằng `readelf`. Cách
kiểm tra đúng: đọc **build info nhúng trong binary** (`go version -m`) — workflow
làm bước này; bước chạy thử bằng qemu đã bỏ.

---

## 2. Bản build sẵn trong `dist/`

| File | Kích thước |
|---|---|
| `dist/cloudflared` | 25 755 808 B (24.6 MB), static, stripped |
| `dist/cloudflared.upx` | 6 080 968 B (5.8 MB) — cùng binary, nén UPX 5.3.0 |
| `dist/cloudflared-2026.11.0-linux-armv7-goarm5.tar.gz` | 9 492 847 B (9.0 MB) |
| `dist/cloudflared-2026.11.0-linux-armv7-goarm5-upx.tar.gz` | 6 087 299 B (5.8 MB) |
| `*.sha256` | sha256 của từng file tar.gz (đã verify khớp) |

```
b78067c76b4f80bc058d1854df0a800121c01f114d776b1cbab68b782c036a57  ...-goarm5.tar.gz
3b8f548ad73cfa764b1402ad3c47cf3ec23150301d2da685fe7a38a022ae7cec  ...-goarm5-upx.tar.gz
```

### Kết quả build (cloudflared `2026.11.0`)

| Mục | Giá trị |
|---|---|
| Toolchain | Go 1.27.4 (Go tự tải theo `go.mod`), host Windows |
| Lệnh | `GOOS=linux GOARCH=arm GOARM=5 CGO_ENABLED=0 go build -trimpath -buildvcs=false -ldflags "-s -w -X main.Version=2026.11.0 -X main.BuildTime=..."` |
| Thời gian | ~60 s |
| Kích thước | **25 755 808 B (24.6 MB)** — static, `-s -w` |
| `gzip -9` | 9 449 074 B (9.0 MB); tar.gz 9 492 847 B |
| ELF | `e_machine=40 (EM_ARM)`, `e_type=2 (EXEC)`, `EABI5`, `e_flags=0x05000002`, không có `INTERP` (static) |
| Build info | `go1.27.4`, `GOOS=linux GOARCH=arm GOARM=5 CGO_ENABLED=0 -trimpath=true` |
| sha256 (binary) | xem `sha256sum`/`Get-FileHash` — đổi theo từng lần build (`BuildTime`) |

Chưa chạy được `--version` tại máy: router không có trên mạng và Windows không có
qemu. Kiểm tra dừng ở mức ELF header + build info (đúng những gì CI kiểm).

### Giảm kích thước — chọn kiểu cài

Đo thật với UPX 5.3.0 (`--best --lzma`): **25 755 808 -> 6 080 968 B (23.6%)**.
`upx -t` pass, và `upx -d` trả lại binary có sha256 **y hệt** bản gốc → nén không
mất mát. Sau khi nén, ELF vẫn `EM_ARM`, `EXEC`, EABI5, không `INTERP`.

| Kiểu | File trên flash | RAM lúc chạy | Start | Ghi chú |
|---|---|---|---|---|
| Binary trần | 24.6 MB (jffs2 nén còn ~10–15 MB) | +0 | nhanh nhất | đơn giản, chạy trực tiếp |
| `tar.gz` 9.0 MB + giải nén ra `/var/tmp` | 9.0 MB | +24.6 MB (tmpfs) | nhanh | `/tmp` chỉ 20 MB → phải `/var/tmp` (35 MB) |
| **UPX 5.8 MB** | **5.8 MB** | +~24 MB tạm thời khi exec | chậm ~0.5–1.5 s | chạy trực tiếp, không cần giải nén |

Khuyến nghị: **dùng bản UPX** nếu muốn nhẹ flash; dùng bản trần nếu ưu tiên tốc
độ start và RAM.

Những cách **không** hiệu quả:

- `gzip` chỉ giảm dung lượng lưu, không giảm RAM; router lại không có `xz`
  (xz cho ~5.5 MB nhưng không giải nén được trên máy).
- `-ldflags "-s -w"` + `-trimpath` đã bật sẵn (bản chính thức của Cloudflare là
  37.1 MB, bản này 24.6 MB).
- Cắt bớt lệnh (`access`, `warp`, `service`…) phải patch source và bảo trì fork,
  chỉ tiết kiệm vài MB → không đáng.

Workflow có input `upx` (mặc định **bật**): build → verify → `upx --best --lzma`
→ `upx -t` → đóng gói cả 2 bản (`*.tar.gz` và `*-upx.tar.gz`).

---

## 3. Dùng workflow

1. Tạo repo GitHub mới (private cũng được), copy `.github/workflows/build-cloudflared.yml`
   vào đúng đường dẫn.
2. Vào **Actions → build-cloudflared-armv7 → Run workflow**:
   - `cloudflared_version`: để trống hoặc `latest` → tự lấy tag mới nhất;
     hoặc nhập tag cụ thể, ví dụ `2026.11.0`.
   - `goarm`: giữ **5**. (Chỉ đổi sang 7 nếu build cho thiết bị khác có VFP.)
   - `make_release`: bật nếu muốn tạo GitHub Release.
3. Hoặc tạo tag `build-*` và push: release tự tạo.
   ```bash
   git tag build-2026.11.0 && git push origin build-2026.11.0
   ```

Artifact tải về:

```
cloudflared-<ver>-linux-armv7-goarm5.tar.gz
cloudflared-<ver>-linux-armv7-goarm5.tar.gz.sha256
cloudflared                      # binary trần, nếu cần
```

Workflow làm các bước:

| Bước | Nội dung |
|---|---|
| Resolve version | `git ls-remote --tags` + `sort -V`, lọc tag dạng `YYYY.M.D` |
| Source | tải `archive/refs/tags/<ver>.tar.gz` (không clone full repo) |
| Go | `actions/setup-go` đọc `go-version-file: src/go.mod` → đúng version cloudflared yêu cầu, có cache module |
| Build | `CGO_ENABLED=0 GOOS=linux GOARCH=arm GOARM=5`, `-trimpath -buildvcs=false -ldflags "-s -w"` |
| Verify | `readelf`: Machine=ARM, không có `INTERP`; `go version -m`: phải có `GOARM=5`, `CGO_ENABLED=0`; chặn `hard-float`; chặn binary > 40 MB |
| Package | `tar.gz` + `sha256`, `upload-artifact` (30 ngày), release nếu được yêu cầu |

Không cần secret nào. Chỉ `permissions: contents: write` để tạo release.

Build tại chỗ (không bắt buộc):

```powershell
.\scripts\build-local.ps1                      # latest
.\scripts\build-local.ps1 -Version 2026.11.0
```

---

## 4. Đưa lên router

Binary 24.6 MB → **không dùng** `toolchain\deploy\push.py` (telnet hex ≈ 55 phút).
Router có sẵn TFTP client (`/usr/bin/tftp`):

```sh
# Trên PC: chạy TFTP server root = thư mục dist (Tftpd64, hoặc `python -m tftpy`)
# Trên router:
cd /mnt/other
tftp -g -r cloudflared-2026.11.0-linux-armv7-goarm5.tar.gz 192.168.2.10
tar -xzf cloudflared-*.tar.gz
chmod 755 cloudflared
./cloudflared --version
```

Kiểm tra chỗ trống trước khi copy (cần ≥ 30 MB):

```sh
df -Pk /mnt/other      # hiện có 43 672 KB trống
```

Nếu chỉ có telnet: nén rồi chia nhỏ, hoặc dùng `push.py` với bản `.tar.gz`
(9 MB → ~20 phút) — chấp nhận được cho một lần cài.

### Test nhanh khi router có mạng

```sh
# 1) copy (TFTP) + giải nén
cd /mnt/other
tftp -g -r cloudflared-2026.11.0-linux-armv7-goarm5.tar.gz 192.168.2.10
tar -xzf cloudflared-2026.11.0-linux-armv7-goarm5.tar.gz
chmod 755 cloudflared

# 2) chạy thử — bước này chưa cần token/mạng
./cloudflared --version
./cloudflared tunnel --help | sed -n '1,10p'

# 3) nếu in ra "2026.11.0" là binary chạy đúng (không SIGILL = soft-float chuẩn)

# 4) bản nhẹ (5.8 MB) — cùng binary, nén UPX
tftp -g -r cloudflared-2026.11.0-linux-armv7-goarm5-upx.tar.gz 192.168.2.10
tar -xzf cloudflared-2026.11.0-linux-armv7-goarm5-upx.tar.gz   # -> cloudflared.upx
chmod 755 cloudflared.upx
./cloudflared.upx --version
```

Kiểm tra sha256 ở PC trước khi copy (router không có `sha256sum`):

```powershell
Get-FileHash .\dist\cloudflared-2026.11.0-linux-armv7-goarm5.tar.gz -Algorithm SHA256
# so với nội dung file .sha256
```

---

## 5. Điều kiện chạy trên router

1. **Đồng hồ đúng.** Router đang sai giờ (1970) → TLS handshake fail. Cần NTP
   trước khi start cloudflared:
   ```sh
   ntpclient -s -h pool.ntp.org    # hoặc date -s "2026-11-14 10:00:00"
   ```
2. **CA bundle.** cloudflared dùng system cert pool; rootfs không có
   `/etc/ssl/certs/ca-certificates.crt`. Tải `cacert.pem` (curl.se/ca) một lần,
   đặt `/mnt/other/ca-certificates.crt`, rồi export:
   ```sh
   export SSL_CERT_FILE=/mnt/other/ca-certificates.crt
   ```
3. **DNS** hoạt động (`/var/tmp/resolv.conf` đã được repeater mode xử lý).
4. **Ra Internet**: TCP 7844 (http2) và/hoặc UDP 7844 (QUIC) — chế độ repeater
   của router hiện NAT ra upstream nên OK nếu upstream cho phép.
5. **RAM**: cloudflared thường 40–70 MB RSS; router còn ~120 MB trống → được,
   nhưng đừng chạy cùng lúc nhiều tiến trình nặng.

Chạy thử:

```sh
cd /mnt/other
export SSL_CERT_FILE=/mnt/other/ca-certificates.crt
./cloudflared tunnel run --token-file /mnt/other/cf.token \
  --logfile /var/tmp/cloudflared.log --loglevel info
```

- Log ghi vào `/var/tmp` (tmpfs) để **không mài flash**; muốn log lâu dài mới
  ghi `/mnt/other`.
- Nếu QUIC chậm/không ổn định: thêm `--protocol http2`.
- Metrics: `--metrics 127.0.0.1:20241`.

`scripts/cloudflared-ctl.sh` (BusyBox) hỗ trợ `start|stop|status|log`:

```sh
/mnt/other/cloudflared-ctl.sh start
```

Nếu muốn tự chạy khi boot, thêm một feature folder `/usercfg/features/80_cloudflared/apply.sh`
gọi `cloudflared-ctl.sh start` (chỉ khi `/mnt/other/cf.token` tồn tại) — theo
đúng cấu trúc `boot.sh` hiện tại. **Chưa đụng gì trên thiết bị.**

---

## 6. Giới hạn / rủi ro

- Kernel 4.1.25: Go 1.27 chạy được (Go yêu cầu ≥ 3.2), nhưng không có
  `io_uring`/`pidfd` mới; cloudflared không cần.
- Không VFP/NEON: AES-GCM phần mềm trên Cortex-A9 chỉ vài chục Mbps; QUIC
  (UDP) thường chậm hơn `--protocol http2` trên CPU này.
- Kiến trúc 32-bit: address space 3 GB (không phải vấn đề với ~70 MB RSS).
- Binary lớn (24.6 MB) + jffs2 nén → thêm ~12–15 MB used trên `/mnt/other`;
  còn ~18 MB trống sau khi cài. Cân nhắc xoá binary test cũ trong `/tmp`.
- `cloudflared` tự update (`update` command) không dùng được trên router này
  (không có dpkg/systemd, ghi flash) → build lại bằng workflow khi cần version mới.
- Bản build này không có FIPS, không có `libpcap` (icmp proxy tắt) — đủ cho
  `tunnel run` thông thường.

