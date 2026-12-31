# Truy cập từ xa qua Cloudflare Tunnel → shell thật

Mục tiêu: từ ngoài Internet vào được shell root của HV3601P, **không mở port,
không port-forward**, dùng tunnel đã có sẵn (token-based, ingress khai báo trên
dashboard Zero Trust).

Lộ trình đã chốt:

* **Bước 0 (A)** — dùng `telnetd` có sẵn của ZTE, expose qua tunnel. **0 dòng code.**
  Mục đích: xác nhận tunnel + Access chạy end-to-end.
* **Bước 1 (B)** — thay bằng SSH server Go (key-only, bind `127.0.0.1:2222`).
  Chỉ làm sau khi bước 0 chạy ổn định.

```
PC/điện thoại                                    Cloudflare edge          router
┌─────────────────┐    TLS 443     ┌──────────────────────┐  outbound 7844  ┌──────────────────────┐
│ cloudflared     │ ─────────────► │  Tunnel + Access     │ ◄────────────── │ cloudflared (70_)    │
│ access tcp      │                │  router.example.com  │                 │  ├─ tcp://127.0.0.1:23│
│ 127.0.0.1:2323  │                │  policy: email OTP   │                 │  └─ /mnt/other/...   │
└─────────────────┘                └──────────────────────┘                 │ telnetd 0.0.0.0:23   │
                                                                             │  └─ cliagent → shell │
                                                                             └──────────────────────┘
```

`telnetd` là plaintext nhưng **chỉ tồn tại trong router**; đoạn ra Internet do
tunnel bọc TLS. Access policy là lớp xác thực duy nhất — sai cấu hình là mất router.

---

## 0. Những gì đã có trên router (không cần cài thêm)

| Thành phần | Trạng thái |
|---|---|
| `cloudflared` | `/mnt/other/cloudflared.upx`, tự start bởi `/usercfg/features/80_cloudflared/apply.sh` (đã có token + CA bundle trong `/usercfg/features/80_cloudflared/cacert.pem`) |
| `telnetd` | `/bin/telnetd` của ZTE, do `cspd`/`cliagent` quản lý (`Startup_CLI_Telnet`, `PROCESSTELNETD`), đọc row DB `TelnetCfg` (`TS_Enable=1`, `TS_Port=23`, `Lan_Enable=1`, `Wan_Enable=0`, `ProcType=0`, `Max_Con_Num=5`) |
| Socket | `telnetd` listen `0.0.0.0:23` → `127.0.0.1:23` dùng được (đã xác nhận trong `analysis/notes/key_symbol.txt`) |
| PTY | CLI của ZTE chạy trên PTY (`CLIFileDirectToPty`, `open pty(pts)`); kernel có `pty_init` + `init_devpts_fs` |

`telnetd` **không nhận tham số dòng lệnh** (`strings` không có `usage`/`-l`/`-p`);
nó đọc `TelnetCfg` qua `gTelnetdCfg`. Không cần `sendcmd`, không cần sửa gì.

---

## 1. Bước 0 — kiểm tra trên router (làm trong LAN trước)

```sh
# 1. clock: cloudflared cần TLS hợp lệ
date

# 2. DNS phân giải được (60_repeater_bridge đã lo /var/tmp/resolv.conf)
curl -sI -m 8 https://api.cloudflare.com | sed -n 1p

# 3. tunnel còn sống?
ps | grep -c cloudflared
ls /var/tmp/cflog
# busybox 1.17.2 KHÔNG có tail/head -> dùng awk lấy 20 dòng cuối
awk '{a[NR%20]=$0} END{for(i=NR-19;i<=NR;i++) if(i>0) print a[i%20]}' \
    /var/tmp/cflog/*.log    # tìm "Registered tunnel connection"

# 4. telnetd đang listen trên 23?  (busybox không có netstat → đọc /proc)
grep -c ':0017 ' /proc/net/tcp
ps | grep telnetd
```

Kỳ vọng: `date` đúng năm, `curl` trả `HTTP/1.1 200` (hoặc `HTTP/2 200`), `ps` có
cloudflared + telnetd, `/proc/net/tcp` có ít nhất 1 dòng `:0017` trạng thái `0A`
(LISTEN).

Nếu clock sai (1970) → tunnel sẽ không kết nối được; `80_cloudflared/apply.sh`
đã có vòng lấy giờ từ header `Date:` của `https://www.google.com` bằng `curl`
(có sẵn `/bin/curl` trên rootfs). Chờ tối đa ~5 phút sau boot rồi kiểm tra lại.

---

## 2. Bước 0 — cấu hình dashboard Cloudflare (Zero Trust)

Điều kiện: tunnel hiện tại là **named tunnel** (token nhúng trong `80_cloudflared`
ứng với tunnel ID `4587997c-…`), nên cần một domain đã add vào Cloudflare. Quick
tunnel (`trycloudflare.com`) chỉ hỗ trợ HTTP/WebSocket, **không** dùng cho TCP.

### 2.1 Public hostname cho TCP

Zero Trust → **Networks → Tunnels** → chọn tunnel đang dùng → tab **Public
Hostname** → **Add a public hostname**:

| Trường | Giá trị |
|---|---|
| Subdomain | `router` (tuỳ ý) |
| Domain | domain của bạn |
| Path | (để trống) |
| Service · Type | **TCP** |
| Service · URL | `localhost:23` |

> Dùng `localhost:23` (không phải IP LAN) vì cloudflared chạy cùng máy với
> telnetd, và `telnetd` listen trên mọi địa chỉ.

### 2.2 Access application (bắt buộc)

Zero Trust → **Access → Applications → Add an application → Self-hosted**:

1. Application domain: đúng hostname ở 2.1 (`router.example.com`).
2. Policy: `Action = Allow`, `Include = Emails` → email của bạn (hoặc
   `Service Token` nếu muốn dùng script).
3. (Nên) `Session duration = 24h`, bật `Instant auth` nếu chỉ dùng OTP.

Không có Access app thì hostname TCP vẫn mở — **đừng bỏ qua bước này**.

### 2.3 Kiểm tra phía Cloudflare

`Networks → Tunnels` phải hiện tunnel **HEALTHY** với ít nhất 1 connector, và
hostname mới nằm trong danh sách. Nếu connector `DOWN`, xem log cloudflared trên
router (mục 1).

---

## 3. Bước 0 — client

Cài `cloudflared` trên PC (Windows: `winget install --id Cloudflare.cloudflared`).

```powershell
# Terminal 1: mở cầu nối cục bộ, lần đầu sẽ mở browser để đăng nhập Access
cloudflared access tcp --hostname router.example.com --url 127.0.0.1:2323
```

Giữ terminal 1 chạy, rồi kết nối client telnet **raw/Telnet mode**:

* PuTTY: Connection type = **Telnet**, Host `127.0.0.1`, Port `2323`
* hoặc `plink -telnet -P 2323 127.0.0.1`
* hoặc Windows Telnet Client:
  `Enable-WindowsOptionalFeature -Online -FeatureName TelnetClient` →
  `telnet 127.0.0.1 2323`

Đăng nhập: user `admin`, password `admin` (mặc định của máy này; tài khoản
telnet lấy từ `DevAuthInfo` row có `AppID=6`, độc lập với web).

### 3.1 Kỳ vọng: vào thẳng shell root

Trên HV3601P V9.2 này `TelnetCfg.ProcType = 0` → **không** qua CLI trung gian,
login xong là shell root luôn (đúng như các phiên probe trước:
`analysis/notes/live_probe.txt` có prompt `/ #` khi login `admin/admin` và chạy
`cat /proc/mtd`, `mount`…).

Nếu firmware khác để `ProcType = 1`, bạn sẽ vào CLI của `cliagent` (`CLI>`);
khi đó gõ:

```
shell
```

(trong bảng lệnh của H3601P V9.0: `shell   Switch to shell.`) → prompt `/ #`.
Nếu vẫn báo `can not switch to shell` thì app `HangMgr.SHELL` đang bận, chờ vài
giây; còn `getpty failed` nghĩa là hết PTY (xem mục 5).

Kiểm tra đúng là PTY:

```sh
readlink /proc/self/fd/0     # /dev/pts/0 hoặc /dev/ttyp0
tty
```

### 3.2 Checklist "đã có shell từ xa"

- [ ] `cloudflared access tcp` không báo lỗi, browser Access login thành công
- [ ] Kết nối telnet vào thấy banner/login của router
- [ ] Login `admin/admin` → prompt `/ #` (nếu vào CLI thì `shell` → `/ #`)
- [ ] `readlink /proc/self/fd/0` = `/dev/pts/N` hoặc `/dev/ttypN`
- [ ] `date`, `ip addr`, `cat /usercfg/boot.log` chạy được
- [ ] Ngắt kết nối, mở lại lần 2 vẫn vào được (Access session còn hiệu lực)

---

## 4. Bảo mật (bắt buộc trước khi dùng thường xuyên)

* Access app + policy email/OTP **luôn bật**; không để hostname trần.
* Không bật `TelnetCfg.Wan_Enable=1` — telnetd chỉ nghe trong LAN/loopback.
* Mật khẩu telnet = row `DevAuthInfo` có `AppID=6` (đang là `admin/admin`, **khác**
  tài khoản web). Đặt mật khẩu mạnh: sai 3 lần bị khoá 60 s (`Max_Auth_Tries`,
  `Auth_Lock_Time`) và có thể tự khoá mình nếu dùng OTP sai liên tục.
* Khi bước 1 (SSH key-only) chạy ổn: tắt telnetd bằng
  `sendcmd 1 DB set TelnetCfg 0 TS_Enable 0` + `sendcmd 1 DB save` → bỏ hẳn
  đường plaintext, chỉ còn SSH qua tunnel.
* Token tunnel hiện được nhúng trong `80_cloudflared/apply.sh` (và có cả comment
  tài khoản admin cũ trong file). Nên chuyển token sang `/mnt/other/cf.token`
  và xoá comment trước khi chia sẻ kit.

---

## 5. Sự cố thường gặp

| Hiện tượng | Nguyên nhân / xử lý |
|---|---|
| Tunnel `DOWN`, log `certificate signed by unknown authority` | Thiếu/sai `SSL_CERT_FILE`; kiểm tra `/usercfg/features/80_cloudflared/cacert.pem` |
| Tunnel `DOWN`, log `x509: certificate has expired` / `failed to verify` | Clock sai → chờ bước lấy giờ bằng `curl`, hoặc `date -u -s "YYYY-MM-DD hh:mm:ss"` |
| `cloudflared access tcp` treo ở "Requesting new certificate" | Chưa login Access; mở URL in ra trong browser |
| Tunnel HEALTHY nhưng telnet không vào | Sai service (`localhost:23` vs `127.0.0.1:23`), hoặc telnetd đã tắt (`TelnetCfg.TS_Enable=0`) |
| Vào được nhưng chỉ có CLI `CLI>` | `TelnetCfg.ProcType=1`; gõ `shell` ở prompt CLI. Nếu firmware không có lệnh này thì dùng bước 1 (SSH) |
| Router hết RAM | cloudflared 40–70 MB + httpd + watchdog; theo dõi `free`, tắt bớt hoặc dùng `--protocol http2` |

---

## 6. Rollback khẩn cấp

```sh
# trên router (LAN) hoặc qua tunnel
kill $(pgrep cloudflared)                 # dừng tunnel
sendcmd 1 DB set TelnetCfg 0 TS_Enable 0
sendcmd 1 DB save                         # tắt telnetd
```

Trên dashboard: xoá public hostname + Access app. Router vẫn truy cập được trong
LAN như bình thường (`192.168.22.253`, hoặc IP trong subnet upstream).

---

## 7. Bước 1 — SSH server Go (chỉ sau khi bước 0 OK)

Thiết kế đã chốt (chi tiết: `analysis/notes/terminal_page_analysis.md` mục 9c):

* `golang.org/x/crypto/ssh` + `github.com/creack/pty`, thuần Go, `CGO_ENABLED=0`,
  `GOOS=linux GOARCH=arm GOARM=5` → binary tĩnh ~6–8 MB, RAM ~8–12 MB.
* Bind `127.0.0.1:2222` — chỉ cloudflared cùng máy vào được, LAN không thấy.
* Auth: **chỉ public key** (`/mnt/other/ssh/authorized_keys`), không password,
  không forward (`-L/-R` từ chối), tối đa 2 session.
* PTY: `mount -t devpts devpts /dev/pts` trong `apply.sh` (`/dev` là devtmpfs nên
  tạo được thư mục, kernel có `init_devpts_fs`, chưa mount sẵn).
* Ingress mới: `tcp://localhost:2222` (+ Access app), client:
  `ssh -o ProxyCommand="cloudflared access ssh --hostname ssh.example.com" root@ssh.example.com`.
* `apply.sh` thứ tự: NTP → DNS → mount devpts → start sshd → start cloudflared;
  watchdog 20 s giống `60_repeater_bridge`.

Cấu trúc sẽ thêm:

```
usercfg/features/71_sshd/
├── apply.sh                 mount devpts + start + watchdog
└── authorized_keys.example  mẫu, bản thật nằm /mnt/other/ssh/authorized_keys
remote_shell/sshd/           source Go + script build (không chép lên router)
```

Chỉ bắt đầu bước này khi checklist 3.2 đã pass, để tách rủi ro "tunnel" khỏi
rủi ro "daemon mới".
