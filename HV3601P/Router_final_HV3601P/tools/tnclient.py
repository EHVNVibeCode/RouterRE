import socket, time, sys

IAC=255; DONT=254; DO=253; WONT=252; WILL=251; SB=250; SE=240

class Telnet:
    def __init__(self, host, port=23, timeout=10):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.s.settimeout(0.4)
        self.raw = b''
    def _neg(self, data):
        out = bytearray(); resp = bytearray(); i = 0
        while i < len(data):
            b = data[i]
            if b == IAC:
                if i+1 >= len(data): break
                cmd = data[i+1]
                if cmd in (DO, DONT, WILL, WONT):
                    if i+2 >= len(data): break
                    opt = data[i+2]
                    if cmd == DO:   resp += bytes([IAC, WONT, opt])
                    elif cmd == WILL: resp += bytes([IAC, DONT, opt])
                    i += 3
                elif cmd == SB:
                    j = data.find(bytes([IAC, SE]), i)
                    if j < 0: break
                    i = j + 2
                else:
                    i += 2
            else:
                out.append(b); i += 1
        if resp:
            try: self.s.sendall(bytes(resp))
            except Exception: pass
        return bytes(out)
    def read(self, timeout=0.4):
        self.s.settimeout(timeout)
        got = b''
        try:
            while True:
                d = self.s.recv(8192)
                if not d: break
                self.raw += d
                got += self._neg(d)
        except socket.timeout:
            pass
        except Exception:
            pass
        return got
    def send(self, s):
        if isinstance(s, str): s = s.encode()
        self.s.sendall(s)
    def read_until(self, markers, idle=0.6, total=25):
        if isinstance(markers, (bytes, str)):
            markers = [markers]
        ms = [m.encode() if isinstance(m, str) else m for m in markers]
        data = b''; start = time.time(); last = time.time()
        while time.time() - start < total:
            chunk = self.read(idle)
            if chunk:
                data += chunk; last = time.time()
            low = data.lower()
            for m in ms:
                if m.lower() in low:
                    return data
        return data
    def close(self):
        try: self.s.close()
        except Exception: pass

def login(host, user, pw, port=23):
    t = Telnet(host, port)
    data = t.read_until([b'login:', b'Login:', b'username:', b'Username:', b'# ', b'$ '], idle=0.8, total=10)
    text = data.decode('latin1')
    if ('login' in text.lower()) or ('username' in text.lower()):
        t.send(user + '\n')
        data2 = t.read_until([b'Password:', b'password:', b'# ', b'$ '], idle=0.8, total=10)
        if 'password' in data2.decode('latin1', 'ignore').lower():
            t.send(pw + '\n')
        data3 = t.read_until([b'# ', b'$ ', b'> ', b'login:'], idle=0.8, total=10)
        t.banner = data + data2 + data3
    else:
        t.banner = data
    return t

def run(t, cmd, marker='__M__'):
    t.send(cmd + '; echo ' + marker + '\n')
    return t.read_until([marker], idle=0.6, total=30)

if __name__ == '__main__':
    host = sys.argv[1] if len(sys.argv) > 1 else '192.168.22.253'
    user = sys.argv[2] if len(sys.argv) > 2 else 'admin'
    pw   = sys.argv[3] if len(sys.argv) > 3 else 'admin'
    cmds = sys.argv[4:] if len(sys.argv) > 4 else ['id', 'uname -a', 'cat /proc/mtd', 'mount', 'cat /proc/cmdline', 'ls -la /']
    t = login(host, user, pw)
    print('===BANNER===')
    print(t.banner.decode('latin1', 'replace'))
    for c in cmds:
        r = run(t, c)
        print('===CMD %s===' % c)
        print(r.decode('latin1', 'replace'))
    t.close()
