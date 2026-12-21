# Toolchain biên dịch C/C++ cho HV3601P (ZTE ZX279128S, ARMv7)

Môi trường cross-compile trên Windows, sinh binary **chạy trực tiếp** trên router
`192.168.2.200` (fw `HV3601P V9.2`, kernel `4.1.25`). Không cần Linux, không cần
WSL, không cần Docker.

Đã kiểm chứng thật trên thiết bị (xem bảng cuối file).

---

## 1. Thông số target (đo trực tiếp trên router)

| Mục | Giá trị |
|---|---|
| `uname -m` | `armv7l`, CPU `ARMv7 Processor rev 1 (v7l)` |
| SoC | ZTE `ZX279128S`, 2× Cortex-A9, `Cpufreq: 1000M` |
| ABI | EABI5 (`CONFIG_AEABI=y`), `CONFIG_THUMB2_KERNEL` = n |
| Kernel | `4.1.25` build bằng `gcc 4.9.3 (Buildroot 2015.08.1)` |
| **FPU** | **`CONFIG_VFP` = n** → kernel KHÔNG bật VFP |
| libc của rootfs | uClibc `0.9.33.2` (`/lib/ld-uClibc-0.9.33.2.so`) |
| BusyBox | `1.17.2` (thiếu `xxd`, `od`, `base64`, `md5sum`, `sha256sum`) |
| RAM | 225 MB tổng, ~120 MB trống |
| Ghi được | `/tmp` (tmpfs 20 MB), `/var` (tmpfs 35 MB), `/mnt/other` (43 MB trống) |

### Hệ quả bắt buộc

1. **Soft-float tuyệt đối.** `CONFIG_VFP=n` nghĩa là mọi lệnh VFP đều trap →
   `Illegal instruction`. Binary hard-float (`arm-linux-gnueabihf`,
   `-mfloat-abi=hard`) **chết ngay khi chạy**.
   Đã thử để chứng minh: cùng source, chỉ đổi `-mfloat-abi=hard` →
   `Illegal instruction`, `RC=132`.
2. **Static musl.** Rootfs chỉ có uClibc 0.9.33.2 và không có header/dev lib, nên
   không link động vào lib của máy được. Binary static musl là self-contained,
   không phụ thuộc `/lib` của router.
3. Binary nên đặt ở `/tmp`, `/var/tmp` hoặc `/mnt/other` — **không** ghi vào
   rootfs (read-only squashfs, không nên đụng flash). `/mnt/other` (mtdblock11,
   jffs2 rw, 43 MB trống) chạy binary trực tiếp được, không cần `/tmp`.

---

## 2. Vì sao dùng Zig

Zig đóng gói sẵn clang + source musl → `zig cc` tự build libc cho target, không
cần sysroot riêng, chạy được trên Windows, xuất ra ELF ARM tĩnh.

Đã cân nhắc và loại:

| Phương án | Lý do loại |
|---|---|
| Toolchain gốc ZTE / Buildroot 2015.08 | Không có trong workspace, không có header uClibc để link |
| `arm-linux-gnueabihf-gcc` (ARM GNU) | Hard-float mặc định → `Illegal instruction`; vẫn cần sysroot |
| MSYS2 + gcc-arm-none-eabi | Không có libc (bare-metal), không link được |
| WSL/Docker + GCC | Máy này không có distro WSL, không có Docker → vẫn phải cài thêm |

---

## 3. Cài đặt

```powershell
cd Z:\VMShare\Router\toolchain
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Script tải Zig `0.17.1` (Windows x64, ~100 MB) và giải nén vào
`C:\dev\toolchains\zig-x86_64-windows-0.17.1\` (đặt ngoài repo vì ~400 MB sau
khi giải nén). Chạy lại script là no-op nếu đã có.

Mỗi shell mới:

```powershell
cd Z:\VMShare\Router\toolchain
. .\env.ps1        # đặt ZIG, CC, CXX, AR, STRIP, CFLAGS, CXXFLAGS, LDFLAGS
```

`bin\cc.cmd` / `bin\c++.cmd` là wrapper `zig cc` / `zig c++` đã kèm target
flags, nên `make`, `cmake`, `meson`, `autotools` dùng được ngay qua `%CC%`,
`%CXX%` (cần cài make riêng, ví dụ MSYS2, nếu muốn dùng chúng).

---

## 4. Build

```powershell
.\build.ps1 examples\hello.c
.\build.ps1 examples\hello.cpp -OutDir out
.\build.ps1 examples\threads.c
.\build.ps1 src\a.c,src\b.c -Name tool        # nhiều file, 1 binary
.\build.ps1 examples\hello.c -DebugBuild      # -O0 -g, không strip
```

Mặc định của `build.ps1`:

```
-target arm-linux-musleabi -mcpu=cortex_a9 -mfloat-abi=soft
-Os -static -ffunction-sections -fdata-sections -Wl,--gc-sections -s
```

Sau khi link, script đọc `e_machine`/`e_flags` của ELF và **cảnh báo nếu binary
không phải soft-float** (bắt đúng lỗi chết người ở mục 1).

Lệnh tương đương nếu không dùng script:

```powershell
zig cc -target arm-linux-musleabi -mcpu=cortex_a9 -mfloat-abi=soft `
       -Os -static -s -o hello hello.c
```

C++ dùng `zig c++` (libc++ static). `-std=gnu++17` mặc định; C là `gnu11`.

---

## 5. Đưa file lên router

Router không có ssh/scp/sftp, không có `base64`/`uudecode`/`md5sum`. Cách dùng:

```powershell
cd deploy
python push.py 192.168.2.200 ..\build\hello /tmp/hello
python run.py  192.168.2.200 "/tmp/hello a b" "uname -a"
```

`push.py` làm 4 bước:

1. File ≥ 200 KB → `gzip -9` trước (BusyBox có `gzip`).
2. Gửi ASCII-hex qua telnet heredoc (`cat > /var/p.hex << 'XEOF'`).
3. Giải mã bằng helper tĩnh `deploy/bin/unhex` (29 KB, tự cài vào
   `/tmp/.unhex` lần đầu). Helper in `unhex: <bytes> bytes fnv=<hash>`, script
   so FNV-1a với hash tính ở máy → phát hiện hỏng bit mà không cần `md5sum`.
4. `gzip -d`, `chmod 755`, kiểm tra lại `wc -c`.

Tốc độ thực đo (telnet, 0.08 s/2 KB):

| File | Kích thước | Thời gian |
|---|---|---|
| `threads` (C) | 28 KB | ~14 s |
| `hello` (C++) | 324 KB | ~33 s |
| `hello_go` (Go) | 1.6 MB | ~90 s |

Lưu ý: pty của telnetd echo lại toàn bộ dữ liệu gửi lên; `push.py` phải đọc bỏ
echo trong lúc gửi, nếu không TCP window đóng và upload treo ở ~70%.

---

## 6. Kết quả kiểm chứng trên router

| Test | Lệnh | Kết quả trên `192.168.2.200` |
|---|---|---|
| C | `/tmp/hello_soft` | `hello from musl arm`, `H1000=7.485470861`, `long=4 ptr=4`, `RC=0` |
| C++17 | `/tmp/hello_cpp 1 2 alpha alpha` | `c++ 201703 ok, args=4 sum_sqrt(100)=671.463`, `RC=0` |
| pthread | `/tmp/threads` | `threads=4 loops=100000 total=1799980 cpus=1`, `RC=0` |
| Go | `/tmp/hello_go test` | `go=go1.27.1 os=linux arch=arm cpus=1`, `float=11.228206`, `RC=0` |
| Hard-float (đối chứng) | `/tmp/hello_hard` | `Illegal instruction`, `RC=132` ✔ đúng như dự đoán |

Ghi chú: `cpus=1` — kernel báo 2 CPU nhưng affinity mask chỉ cho 1; không ảnh
hưởng biên dịch. Đồng hồ hệ thống đang sai (1970) — lỗi NTP/RTC của thiết bị,
không liên quan toolchain.

### Chạy từ phân vùng flash lớn (`/mnt/other`)

Đã test binary đặt trên `/dev/mtdblock11` (jffs2, `rw,relatime`, **không có
`noexec`**, 43.5 MB trống):

| File | Kích thước | Chạy |
|---|---|---|
| `/mnt/other/bin/hello_c` | 25 256 B | OK, `RC=0` |
| `/mnt/other/bin/hello_cpp` | 323 736 B | OK, `RC=0` |

→ Chạy được trực tiếp từ flash, không cần copy sang `/tmp`. Flash chỉ tăng
1 KB block usage khi thêm ~350 KB (jffs2 nén). Lưu ý: mỗi lần ghi/xoá đều tiêu
hao flash, nên chỉ để binary chạy lâu dài ở đây, test thì dùng `/tmp`.

---

## 7. Go (khả thi — đã chạy)

Go có sẵn trên máy (`go1.27.1 windows/amd64`), cross-compile thuần Go, không
cần toolchain C:

```powershell
$env:GOOS='linux'; $env:GOARCH='arm'; $env:GOARM='5'; $env:CGO_ENABLED='0'
go build -trimpath -ldflags='-s -w' -o hello_go hello.go
```

- **Phải dùng `GOARM=5`** (soft-float). `GOARM=7` phát sinh lệnh VFP và sẽ
  `Illegal instruction` trên kernel này.
- `CGO_ENABLED=0` để không kéo cc vào; nếu cần cgo thì trỏ `CC` về `bin\cc.cmd`
  (khi đó phải giữ `GOARM=5` + `-mfloat-abi=soft`).
- Binary hello ~1.6 MB; dịch vụ thật thường 3–8 MB → cân nhắc `/mnt/other`
  (43 MB trống) thay vì `/tmp` (20 MB).

---

## 8. .NET AOT (KHÔNG khả thi — dừng)

- Máy chỉ có **runtime** .NET (5→10), **không có SDK** → không build được project
  nào, kể cả `dotnet publish` thường.
- Native AOT cho `linux-arm` không hỗ trợ cross-OS: cần host Linux (hoặc
  container Linux) cùng toolchain `clang` + `objcopy` cho ARM. Trên Windows
  `dotnet publish -r linux-arm -p:PublishAot=true` sẽ báo lỗi cross-compilation.
- Có thể chạy `-r linux-arm --self-contained` (không AOT), nhưng cần cài SDK và
  binary ~70 MB + JIT, không phù hợp router 225 MB RAM / 43 MB chỗ trống.

→ Theo yêu cầu: **dừng phần .NET**.

---

## 9. Cấu trúc

```
toolchain/
├─ README.md              file này
├─ setup.ps1              tải + giải nén Zig vào C:\dev\toolchains
├─ env.ps1                dot-source: ZIG/CC/CXX/CFLAGS/LDFLAGS
├─ build.ps1              build C/C++ + kiểm tra soft-float
├─ bin/
│  ├─ cc.cmd              zig cc + target flags
│  └─ c++.cmd             zig c++ + target flags
├─ examples/
│  ├─ hello.c             stdio, uname, double, time
│  ├─ hello.cpp           STL, iostream, exception
│  └─ threads.c           pthread + sysconf
└─ deploy/
   ├─ push.py             upload qua telnet (hex + gzip + unhex + FNV)
   ├─ run.py              chạy lệnh trên router, in RC
   ├─ tnclient.py         telnet client dùng chung
   ├─ unhex.c             source helper giải mã hex
   └─ bin/unhex           helper đã build sẵn (29 KB, static musl)
```

## 10. Giới hạn cần biết

- Không link được với lib của router (uClibc 0.9.33.2, `libcspd`, `libwlan`…).
  Nếu buộc phải gọi API của ZTE thì phải có toolchain uClibc gốc + header —
  hiện không có trong workspace.
- Binary static không dùng được NSS/dlopen; DNS phải tự đọc `/etc/resolv.conf`.
- Không có `gdb`/`strace` trên thiết bị → debug bằng log ra stderr.
- Đã test trên `192.168.2.200`. Các artifact test nằm ở `/tmp/hello_*`,
  `/tmp/threads`, `/tmp/hello_go`, `/tmp/.unhex` (tmpfs, mất khi reboot).
