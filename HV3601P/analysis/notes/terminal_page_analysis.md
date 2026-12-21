# Phân tích: thêm trang "Terminal" vào Management & Diagnostic

Trạng thái: **phân tích tĩnh trên rootfs đã dump** (router offline, không kết nối, không sửa gì).
Mọi kết luận dưới đây rút từ file thật trong `analysis/rootfs/...`; phần "cần xác minh trên máy"
là những điểm chỉ kiểm tra được khi router online.

---

## 1. Kết luận nhanh

**Khả thi.** Nhưng không phải "mở một shell tương tác" (PTY) — đó là **command console**:
gõ lệnh → gửi → xem output (mỗi lệnh là một `sh -c` mới, không giữ phiên, không chạy được
`vi`/`top` dạng tương tác).

Lý do khả thi:

* httpd chạy Lua 5.1.4 đầy đủ (`liblua.so` stock: `luaopen_io`, `luaopen_os`, `luaopen_lfs`,
  có `popen`), gọi `luaL_openlibs` + `luaL_openweblibs`.
* Script web (`.lp` / `_lua.lua`) chạy trong env có `io`, và `__index = _G` nên `os` cũng
  với tới được (`thinklua/cgilua/cgilua.lua`: `env`, `__index`, `_G`, `setmetatable`;
  `view_assemble/view_logic_impl.lua` truyền thẳng `io` vào env của view).
* Framework **đã** dùng `os.execute` ở runtime (`thinklua/common_lib/file_utils.lua`:
  `os.execute("mkdir -m 0770 ...")` cho thư mục session) → fork/exec trong tiến trình httpd
  hoạt động trên máy thật.
* Cơ chế chèn file vào web root đã chạy thật: bind-mount file từ `/usercfg` (features
  20/30/40/50). Không cần ghi rootfs.
* Có sẵn 3 kiểu route để gắn UI/endpoint: `menuView` (khung trang), `menuData` (backend XML),
  `hiddenView` / `hiddenData` (trang ẩn, trỏ thẳng file) — `thinklua/router/router_table_conf.lua`.

**Rủi ro chính:** web UI chạy bằng `root` (`/etc/passwd` chỉ có `root`), nên trang này
= root RCE qua web. Phải có whitelist/token/timeout và nên tắt mặc định.

---

## 2. Bằng chứng kỹ thuật (đường dẫn trong `analysis/rootfs/`)

| Thành phần | File | Kết luận |
|---|---|---|
| Route → handler | `home/httpd/thinklua/router/router_table_conf.lua` | `menuView`→`getFuncAreaFiles`, `menuData`→`getFuncAreaData`, `hiddenView`→`getViewFile`, `hiddenData`→`getDataFile` |
| Khung trang | `home/httpd/thinklua/view_assemble/view_table_conf.lua` | `menuView` → `../template/subcommonpageFrame.lp`; `menuViewWholePage` → `../template/template.lp` |
| URL trang | `home/httpd/thinklua/template/template_menu_js.lp` | `/?_type=menuView&_tag=<pageID>&Menu3Location=0` |
| Trang ẩn | `home/httpd/thinklua/page_mgr/hidden_table_conf.lua` | entry `{basicType,urlPath,fileName,needLogin,right,needSessUpdate}`, có `modulesPath=../../webmodules/modules/` |
| Handler trang ẩn | `home/httpd/thinklua/page_mgr/hidden_page_logic.lua` | `getViewFile/getDataFile` + `isFileExist(file)` + `isLogined` + `checkRightPassed(right)` |
| Menu | `home/httpd/webmodules/config/dmenu.lua` | `mgrAndDiag` → `statusMgr`, `accountMgr`, `telnetMgr`, `loginTimeoutMgr`, `devMgr`(reboot/reset/firmware/usercfg), `mirror`, `dongleMgr`, `remoteMgr`, `logMgr`, `networkDiag`, ... |
| Hook menu | `home/httpd/webmodules/config/dmenu_modifier.lua` | vendor dùng `dmenu:newPage/newArea/remove/insertBefore`; file được nạp bằng `loadfile` (`page_mgr/menu_tree_mgr.lua`) → overlay plaintext được |
| Page/Area API | `home/httpd/thinklua/page_mgr/menu_tree_mgr.lua` | `newPage{id,name,right,pageHelp,children,extData,areas}`, `newArea{area,right,filterFunc,backendFile,extData,needSessUpdate}`, `MenuNode:appendTo(menuid)`, `doMenuTrimming` xoá area nếu file không tồn tại |
| Exec | `home/httpd/thinklua/common_lib/file_utils.lua`, `home/httpd/thinklua/view_assemble/view_logic_impl.lua`, `home/httpd/thinklua/cgilua/cgilua.lua` | `os.execute` chạy thật; env view có `io`; env kế thừa `_G` |
| CSRF | `home/httpd/thinklua/template/commpage_status_comm.lp` | `dataPost()` thêm `_sessionTOKEN` + header `Check: asyEncode(sha256(body))`; `dataTransfer()` chỉ `$.ajax` thuần |
| Token | `home/httpd/thinklua/template/template.lp`, `subcommonpageFrame.lp` | biến JS `_sessionTmpToken` (lấy từ session `sess_token`) có trên mọi trang |
| Quyền | `home/httpd/thinklua/page_mgr/hidden_page_logic.lua`, `user_mgr/usermgr_logic_impl.lua` | `needLogin`, `right` (number), `isRightsMeeted/checkRightPassed` |
| Ghi rootfs | root `/` = jffs2 **ro**; `/usercfg` mtdblock4 jffs2 rw 2 MB (21% dùng, ~1.6 MB trống); `/var` tmpfs 35 MB; `/tmp` tmpfs 20 MB | phải bind-mount; file mới để trong `/usercfg` |
| Kích thước web root | `home/httpd/webmodules/modules`: 334 file, 1.3 MB | copy sang tmpfs rồi bind-mount là rẻ |

Kích thước/ảnh hưởng: `mgrAndDiag` hiện **không** có area file dùng chung kiểu "terminal";
mọi `*_t.lp` trong `modules/` đều đang được dùng (kể cả file include động như
`networkdiag_ping_t.lp`, `topo*_common_t.lp`), nên **không có file "chết" để mượn** an toàn.

---

## 3. Kiến trúc đề xuất

Điểm mấu chốt: `hiddenView` nhận `fileName` **trực tiếp** (không lọc `..`/absolute — chỉ
`_tag` của request bị `filterIllegalPath`), nên endpoint chạy lệnh không cần file nào
trong rootfs. `Area.area` cũng là chuỗi config do mình đặt và cũng không bị lọc.

### Phương án A — "đúng yêu cầu", khuyến nghị

Thêm 1 page mới **Terminal** là con của `mgrAndDiag` (ngang hàng `networkDiag`).

```
/usercfg/features/70_terminal/
  apply.sh
  dmenu_modifier.lua              # wrapper plaintext -> sẽ bind-mount đè webmodules/config/dmenu_modifier.lua
  dmenu_modifier.orig.lua         # bản copy bytecode vendor (16991 B)
  hidden_table_modifier.lua       # wrapper plaintext -> bind-mount đè thinklua/page_mgr/hidden_table_modifier.lua
  hidden_table_modifier.orig.lua  # bản copy bytecode vendor (733 B)
  terminal_t.lp                   # UI (nằm trong khung trang, tab "Terminal")
  terminal_cmd.lp                 # endpoint chạy lệnh (hiddenView), trả fragment HTML
```

* `terminal_t.lp` được đưa vào `webmodules/modules/` bằng **bind-mount thư mục**:
  copy `modules/` (1.3 MB) sang `/var/httpd_modules` rồi `mount -o bind /var/httpd_modules
  /home/httpd/webmodules/modules`. Cách khác: symlink farm trỏ tới bản bind của thư mục gốc
  (nhẹ hơn, nhưng thêm 1 bước bind + 334 symlink).
* `dmenu_modifier.lua` (wrapper): `loadfile(orig)` → gọi `mod.dmenu(dmenu)` như vendor, rồi
  `dmenu:newPage{ id="terminal", name=..., pageHelp=..., areas={ dmenu:newArea{ area="terminal_t.lp" } } }`
  và `page:appendTo("mgrAndDiag")`.
* `hidden_table_modifier.lua` (wrapper): `addItem{ basicType="view", urlPath="terminal_cmd.html",
  fileName="/usercfg/features/70_terminal/terminal_cmd.lp", needLogin=true }`.
* `apply.sh`: 3 bước mount (dir + 2 file), idempotent (`umount` trước), log `/usercfg/boot.log`.
  `boot.sh` đã chạy feature rồi restart httpd 1 lần → menu/area được dựng lại sau khi mount.

Ưu: đúng UX yêu cầu, không mất tính năng vendor nào.
Nhược: phải copy/bind cả thư mục `modules` (1.3 MB tmpfs mỗi lần boot).

### Phương án B — "không đụng thư mục modules"

Giống A nhưng `Area.area = "../../../../usercfg/features/70_terminal/terminal_t.lp"`.
Không copy `modules`, chỉ 2 file bind-mount (2 wrapper).
Nhược: tên area chứa `../` có thể lọt vào id/tab DOM do JS vendor dùng `area` làm khoá view
(`queryAccessibleAreaViews` → `getAttribute("area")`), rủi ro vỡ tab/selector. **Phải test máy thật.**

### Phương án C — "ít xâm lấn nhất" (không thêm mục menu)

Bind-mount đè `webmodules/modules/networkdiag_diagmgr_t.lp` bằng overlay:
`cgilua_lp.include` bản gốc rồi in thêm khối "Terminal" (input + output + JS gọi
`terminal_cmd.html`). Terminal nằm cuối trang **Management & Diagnostic → Diagnosis**.
Chỉ 2 bind-mount file, không copy thư mục, không sửa menu. Nhược: không phải mục menu riêng.

### Phương án D — không viết code

Bật telnet (`telnetMgr`) / SSH (nếu có binary trong part khác) → shell thật, có PTY.
Không đáp ứng "trang web", nhưng an toàn và đúng nhu cầu "chạy lệnh trên router" hơn.

---

## 4. Luồng request (phương án A)

1. Người dùng bấm menu → JS `AjaxPageGet("/?_type=menuView&_tag=terminal&Menu3Location=0")`
   → `getFuncAreaFiles` kiểm `isLogined` + `checkMenuAccessible("terminal")` → render
   `subcommonpageFrame.lp` + include `terminal_t.lp`.
2. `terminal_t.lp` in form (input `cmd`, nút Run, `<pre id="term_out">`) + JS:
   `$.ajax({url:"/?_type=hiddenView&_tag=terminal_cmd.html", type:"POST",
   data:{cmd:..., _sessionTOKEN:_sessionTmpToken}, dataType:"html"})`.
3. `hidden_page_logic` kiểm `needLogin`, `right`, `isFileExist` → `view_logic_impl` set
   `Content-Type: text/html`, `include("/usercfg/.../terminal_cmd.lp")` → script chạy lệnh,
   in fragment (output đã escape HTML), trả về.
4. JS đổ vào `#term_out` (dùng `.html()` với fragment đã escape, hoặc `.text()`).

Backend không dùng `menuData` để tránh pipeline serialize XML/OBJ (`data_logic_impl` yêu cầu
file trả về `table` + rule `data_table_conf` — hiện rỗng) → ít phụ thuộc, dễ kiểm soát.

---

## 5. Chạy lệnh: kỹ thuật + giới hạn

```lua
-- terminal_cmd.lp (mô tả, không phải code cuối)
io.open("/tmp/.term.sh","w"):write(cmd):close()
os.execute("cd /; timeout -t 10 sh /tmp/.term.sh 2>&1 </dev/null "
        .. "| sed -n '1,200p;200q' | cut -c1-400 > /tmp/.term.out")
```

* `timeout -t 10` (busybox 1.17.2 dùng `-t`), `sed -n '1,200p;200q'` cắt 200 dòng,
  `cut -c1-400` cắt dòng dài → output có trần, không đầy `/tmp` (20 MB).
* `cd /` + `PATH=/sbin:/bin:/usr/sbin:/usr/bin` vì CWD của httpd là
  `/home/httpd/thinklua/page_mgr`.
* escape `<`, `>`, `&` trước khi in; client dùng `.text()` là an toàn nhất.
* Không có PTY ⇒ không chạy được `vi`, `top` liên tục, `less`; không giữ `cd`/env giữa 2 lệnh.
* httpd là 1 tiến trình ⇒ lệnh dài **chặn toàn bộ web UI**. Vì vậy `timeout` là bắt buộc,
  và nên chặn/không khuyến khích lệnh chạy nền dài (`sleep 999 &`).

---

## 6. Bảo mật

Đây là backdoor root nếu không khoá:

* `root` (chỉ có user root trong `/etc/passwd`); ai có admin web = root shell.
* `hiddenView` **không** tự kiểm `_sessionTOKEN` (chỉ `needLogin` + `right`) ⇒ endpoint phải
  tự so `cgilua.POST._sessionTOKEN` với `session_get(sess_id,"sess_token")`, sai → 403.
* Chống CSRF: token ở trên + kiểm `REMOTE_ADDR` thuộc LAN (`br0`), không mở WAN.
* Chống XSS: escape output; không nhận HTML từ client.
* Chống lạm dụng: `terminal.enable` (file cờ trong `/usercfg`) — mặc định **tắt**;
  whitelist lệnh (`/usercfg/terminal.allow`) là mặc định an toàn; log lệnh vào
  `/var/tmp/terminal.log` (xoay 32 KB) để không đầy `/usercfg`.
* Nên có nút confirm + hiển thị rõ "chạy bằng quyền root".

---

## 7. Cần xác minh khi router online

1. `id` của tiến trình httpd (kỳ vọng `uid=0(root)`).
2. `io.popen("id"):read("*a")` trong 1 `.lp` tạm → xác nhận có `popen`/`/bin/sh`.
3. `os.execute` + `timeout -t` + `sed`/`cut` đúng cú pháp busybox trên máy.
4. `/?_type=hiddenView&_tag=...` với `fileName` **tuyệt đối** `/usercfg/...` (nếu fail →
   dùng `../../../../usercfg/...` hoặc copy vào overlay `modules`).
5. `view_logic_impl` có prepend `modulesPath` cho `fileName` tuyệt đối không.
6. Area dùng đường dẫn `../..` (phương án B): tab/DOM/JS có chịu được tên lạ không.
7. `dmenu:newPage` + `appendTo("mgrAndDiag")` hiện đúng mục, đúng thứ tự.
8. Nhãn menu: `langen.lua` **không có** key "Terminal"/"Console" — kiểm tra fallback
   (`name="Terminal"` hiển thị nguyên văn hay rỗng). Nếu rỗng → overlay `langen.lua`
   (wrapper `loadfile` bản gốc + thêm key) hoặc dùng key có sẵn.
9. Bind-mount thư mục `modules` (nếu dùng A): httpd load đủ 334 file, không 404 trang khác.
10. Thứ tự boot: `apply.sh` chạy trước khi httpd restart; menu không bị `doMenuTrimming`
    xoá page (area file phải tồn tại lúc dựng menu).
11. Token: POST sai `_sessionTOKEN` → bị chặn; POST đúng → chạy.
12. Đo thời gian treo UI khi chạy lệnh ~5 s (xác nhận httpd đơn luồng).
13. Reboot → mount lại, feature idempotent, `/usercfg` không bị đầy (chỉ ~1.6 MB trống).

---

## 8. Khối lượng

* Phương án A: ~3 script Lua/HTML (150–250 dòng tổng), 2 wrapper + 2 bản copy bytecode,
  1 `apply.sh` (~40 dòng), sửa `boot.sh` (đã tự chạy mọi `features/*/apply.sh`).
* Thời gian: ~1 ngày code + 1 buổi test trên máy thật (phụ thuộc mục 7).

## 9b. Shell thật, chạy riêng (không phụ thuộc trang quản trị)

Kết luận: **được, và thực tế đã có sẵn** — shell thật không đi qua httpd.

### 9b.1 Đã có: ZTE telnetd

| Bằng chứng | Chi tiết |
|---|---|
| `/bin/telnetd` (58 621 B, ELF uClibc) | daemon riêng của ZTE, không phải applet busybox |
| `refs_all.txt` | `cspd` quản lý `telnetd`; `sendcmd` có `PROCESSTELNETD`; `telnetd` đọc `gTelnetdCfg` |
| `config.from_zcu.xml` | `<Tbl name="TelnetCfg">`: `TS_Enable=1`, `TS_Port=23`, `Lan_Enable=1`, `Wan_Enable=0`, `Max_Con_Num=5` |
| `key_symbol.txt` (netstat) | PID 957 `telnetd` listen `0.0.0.0:23`, có 1 session established |
| strings telnetd | `Login:`, auth `APPID_SHELL`, lock sau N lần sai, timeout 60 s, `SwitchToShell`, `/bin/cliagent`, `/var/tmp/shell_%s` |

⇒ Telnet **đã bật sẵn** trên LAN, độc lập hoàn toàn với httpd. Trang `telnetMgr` chỉ ghi
row `TelnetCfg`; mà trên firmware này **trang đó còn không tồn tại**
(`networkdiag_telnetmgr_t.lp` / `_lua.lua` không có trong `webmodules/modules` → bị
`doMenuTrimming` xoá), nên telnet đang chạy thuần nhờ DB mặc định của nhà máy.

Kiểm tra PTY của session hiện tại: trong shell gõ `readlink /proc/self/fd/0`
(kỳ vọng `/dev/pts/N` hoặc `/dev/ttypX`; nếu là `socket:[...]`/`pipe:[...]` thì shell
chạy trên pipe, không phải PTY).

### 9b.2 Kernel/PTY đã sẵn sàng cho daemon tự viết

* `pty_init`, `init_devpts_fs` trong ksymbol → kernel bật PTY + devpts.
* `/proc/devices`: `2 pty`, `3 ttyp`, `5 /dev/ptmx`, `128 ptm`, `136 pts`.
* `/proc/filesystems` có `devpts`; `/dev` là devtmpfs nên `/dev/ptmx` có lúc chạy.
* `/lib/libutil-0.9.33.2.so` có (uClibc `forkpty`/`openpty`), `/lib/libcrypto.so.1.0.0` có.

### 9b.3 Các lựa chọn (không dùng httpd)

| Cách | PTY thật | Mã hoá | Phụ thuộc | Effort |
|---|---|---|---|---|
| Telnetd có sẵn (port 23) | Có | Không | cspd + DB `TelnetCfg` | 0 (đã chạy) |
| Daemon TCP+PTY tự viết (port riêng) | Có | Không (hoặc TLS tự thêm) | chỉ `/usercfg` + `boot.sh` | ~200–300 dòng C, 1 ngày |
| Dropbear SSH (static, cross-compile) | Có | Có | binary tự build (~600–900 KB) | 1–2 ngày build/test |
| HTTP terminal riêng (xterm.js + WS/SSE) | Có | TLS nếu thêm | server riêng + browser | 2–3 ngày |
| Console serial `ttyAMA0` 115200 | Có | — | cần cáp UART | 0 |

Daemon TCP+PTY (khuyến nghị nếu muốn tách hẳn ZTE):
`/dev/ptmx` → `grantpt/unlockpt/ptsname` → `fork` + `setsid` + `TIOCSCTTY` +
`dup2` 0/1/2 → `exec /bin/sh`; `TIOCSWINSZ` khi client resize; mật khẩu trong
`/usercfg/shell.pass`; allowlist IP; log `/var/tmp/shellsvc.log`; chạy từ `boot.sh`
bằng `( setsid /usercfg/bin/shellsvc 2323 & )` + watchdog như 60_repeater_bridge.
Build: `toolchain\build.ps1` (Zig `arm-linux-musleabi`, soft-float, static).

Lưu ý: busybox **không** có `telnetd`/`inetd`/`nc`/`vi`, rootfs **không** có dropbear
(đã quét toàn bộ partition), nên "shell thật" phải dùng telnetd có sẵn hoặc binary tự build.
Telnet là plaintext: chỉ nên dùng trong LAN; ra Internet thì cần SSH/TLS.

### 9b.4 Vì sao trang web không thể là PTY thật

httpd là 1 tiến trình, không WebSocket, không streaming nhị phân, mỗi request phải
kết thúc và trả XML/HTML trọn gói. Muốn PTY trên browser phải có server riêng
(mục 9b.3) + xterm.js — tức là "chạy riêng", không nằm trong UI quản trị.

---

## 9c. Truy cập từ xa qua Cloudflare Tunnel (đã có cloudflared)

Bối cảnh: `cloudflared/` đã build sẵn cho router (`GOARM=5`, static, UPX 5.8 MB),
chạy `tunnel run --token-file` (ingress khai báo trên dashboard), outbound 7844
→ **không cần mở port, không cần port-forward**, hợp với repeater sau CGNAT.

### 9c.1 Ba cách expose shell qua tunnel

| Cách | Ingress (dashboard) | Client | PTY | Mã hoá | Code |
|---|---|---|---|---|---|
| A. Telnetd có sẵn | `tcp://localhost:23` | `cloudflared access tcp` + telnet | Có | Tunnel TLS (telnet plaintext chỉ trong router) | 0 |
| B. SSH server Go (khuyến nghị) | `tcp://localhost:2222` | `ssh -o ProxyCommand="cloudflared access ssh ..."`; hoặc browser SSH của Zero Trust | Có | SSH trong tunnel | ~200 dòng Go |
| C. Web terminal Go + xterm.js | `http://localhost:7681` | Browser (điện thoại/laptop) | Có | HTTPS edge + WS trong tunnel | ~300–400 dòng Go |

Cả 3 đều đặt sau **Cloudflare Access** (email OTP / service token) nên chỉ tài khoản
được phép mới vào được, dù hostname là public.

### 9c.2 Vì sao chọn B (SSH) thay vì telnet

* Telnet = plaintext + mật khẩu admin + ZTE CLI (`cliagent`) rồi mới `shell`; khoá
  đăng nhập sau N lần sai có thể tự khoá mình.
* SSH: chỉ public key (`authorized_keys`), không mật khẩu → không brute-force được;
  client chuẩn (Windows OpenSSH, Termius, JuiceSSH), `ProxyCommand` hỗ trợ sẵn.
* Bind **127.0.0.1:2222** → chỉ cloudflared (chạy cùng máy) vào được; LAN không thấy.
* Go đã được chứng minh chạy trên máy này (cloudflared GOARM=5) → không rủi ro ABI.
* Thư viện: `golang.org/x/crypto/ssh` + `github.com/creack/pty` (thuần Go, không cgo),
  vendor bằng `go mod vendor` trên PC; build `GOOS=linux GOARCH=arm GOARM=5 CGO_ENABLED=0`.
  Binary ~6–8 MB (UPX ~2.5 MB), RAM ~8–12 MB.

### 9c.3 Điều kiện kỹ thuật đã kiểm tra

| Mục | Kết quả |
|---|---|
| PTY | kernel có `pty_init`, `init_devpts_fs`, major `128 ptm`/`136 pts`, legacy `2 pty`/`3 ttyp`, `/dev/ptmx` |
| devpts | **chưa mount** (`/etc/fstab` không có, `/etc/rc` không mount) → `apply.sh` phải `mount -t devpts devpts /dev/pts`, hoặc dùng legacy `/dev/pty[p-za-e][0-9a-f]` (ZTE telnetd dùng cách này) |
| Go | cloudflared GOARM=5 static đã build + verify ELF; Go 1.27.4 trên PC |
| Flash | `/mnt/other` 43 MB trống (cloudflared ~6–25 MB tuỳ bản) |
| RAM | 225 MB, ~120 MB trống; cloudflared 40–70 MB + sshd 10 MB + httpd → vừa, nhưng là điểm cần theo dõi |
| Mạng | repeater NAT ra upstream; tunnel chỉ cần outbound 7844 (http2/QUIC) |
| Thời gian/DNS | cloudflared cần clock đúng + CA bundle (`SSL_CERT_FILE=/mnt/other/ca-certificates.crt`) + DNS của repeater |

### 9c.4 Kế hoạch triển khai

1. **Bước 0 (kiểm chứng tunnel)**: chạy `cloudflared-ctl.sh start`, thêm hostname
   `tcp://localhost:23` + Access, thử `cloudflared access tcp --hostname ... --url 127.0.0.1:2323`
   rồi telnet vào. Xong bước này là đã có shell từ xa (tạm thời).
2. **Bước 1**: build SSH server Go, đặt `/mnt/other/sshd` (hoặc `/usercfg/bin/`),
   key trong `/mnt/other/authorized_keys`, log `/var/tmp/sshd.log`.
3. **Bước 2**: feature `70_cloudflared/apply.sh` + `71_sshd/apply.sh`:
   NTP → DNS → `mount -t devpts` → start sshd → start cloudflared; watchdog/retry.
4. **Bước 3 (tuỳ chọn)**: thêm web terminal (cùng binary hoặc binary riêng) cho điện thoại.
5. **Bước 4**: khoá bảo mật: iptables chặn 2222/7681 từ br0; kill switch
   (`/mnt/other/ssh.enable`); giới hạn số session; log đăng nhập.

### 9c.5 Rủi ro

* Root shell ra Internet = mức rủi ro cao nhất; Access policy sai = mất router.
  Bắt buộc: key-only, Access bật, bind loopback, không dùng mật khẩu yếu.
* Cloudflared chiếm 40–70 MB RAM thường trực; nếu router chạy repeater + watchdog
  + cloudflared + sshd cùng lúc cần theo dõi OOM.
* Token/khóa nằm trên flash (`/mnt/other`, jffs2 rw) → ai tháo flash đọc được;
  chấp nhận được với thiết bị gia đình, nhưng nên dùng service token riêng.
* Firmware update có thể xoá `/mnt/other` → giữ bản build + script trong workspace
  để cài lại.

---

## 9. Không làm được / không nên

* Không phải shell tương tác/PTY; không stream output; không giữ session shell.
* Không ghi file mới vào rootfs (jffs2 ro) — chỉ bind-mount từ `/usercfg` hoặc `/var`.
* Không nên mở endpoint không token, không timeout, không giới hạn output.
* Không nên dùng `menuData` cho endpoint này (pipeline XML/OBJ phức tạp, dễ vỡ khi thiếu rule).
