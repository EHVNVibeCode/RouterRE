#!/usr/bin/env python3
"""push.py - upload a file to the HV3601P router over telnet.

The router has no ssh/scp/sftp and no base64/uudecode, so the transport is:
ASCII hex over a telnet heredoc, decoded on the device.  A tiny static helper
(deploy/bin/unhex) does the decoding and prints a FNV-1a hash, which this
script compares with the local one -- the device has no md5sum/sha256sum.

Files above --gzip-threshold are gzip-compressed before the hex step
(BusyBox has gzip), which cuts transfer time ~2x for ELF binaries.

usage:
  python push.py <host> <local_file> [remote_path]
                 [--user admin] [--password admin]
                 [--gzip/--no-gzip] [--timeout 900]

examples:
  python push.py 192.168.2.200 ..\\build\\hello /tmp/hello
  python push.py 192.168.2.200 hello_go       # -> /tmp/hello_go (auto gzip)
"""
import argparse
import binascii
import gzip
import io
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tnclient import login  # noqa: E402

HELPER_REMOTE = '/tmp/.unhex'
HELPER_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bin', 'unhex')


def fnv1a(data):
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def last_int(text, default=-1):
    """Last purely-numeric line in command output (ignores echoed commands)."""
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.isdigit():
            return int(line)
    return default


class Dev:
    def __init__(self, host, user, password):
        self.t = login(host, user, password)
        self.seq = 0
        self.drain(1.0, 5)

    def drain(self, idle=0.7, total=20):
        buf = b''
        start = last = time.time()
        while time.time() - start < total:
            c = self.t.read(0.35)
            if c:
                buf += c
                last = time.time()
            elif time.time() - last > idle:
                break
        return buf.decode('latin1', 'replace')

    def sh(self, cmd, idle=0.7, total=30):
        """Run a command and wait for a unique marker; returns its output."""
        self.drain(0.25, 3)
        self.seq += 1
        mark = 'ZP%dZ' % self.seq
        # the pty echoes the command line, so build the marker at runtime:
        # echo ZP""7Z  -> echo of input shows ZP""7Z, output is ZP7Z
        self.t.send(cmd + '; echo ZP""%dZ\n' % self.seq)
        buf = b''
        start = time.time()
        while time.time() - start < total:
            c = self.t.read(0.35)
            if c:
                buf += c
                if mark.encode() in buf:
                    break
        text = buf.decode('latin1', 'replace')
        return text.split(mark)[0]

    def write_hex(self, data, remote_hex, chunk=48, delay=0.08, progress=True):
        hx = binascii.hexlify(data).decode()
        lines = [hx[i:i + 32] for i in range(0, len(hx), 32)]
        self.t.send("cat > %s << 'XEOF'\n" % remote_hex)
        time.sleep(0.2)
        old = self.t.s.gettimeout()
        self.t.s.settimeout(120)          # large uploads must not hit the 0.4 s read timeout
        try:
            for i in range(0, len(lines), chunk):
                self.t.send('\n'.join(lines[i:i + chunk]) + '\n')
                time.sleep(delay)
                # the pty echoes everything back; drain it or the TCP window
                # closes and sendall() blocks forever on big files
                if (i // chunk) % 8 == 0:
                    self.t.read(0.005)
                    self.t.s.settimeout(120)   # read() changed it
                if progress and (i // chunk) % 200 == 199:
                    print('    %d%%' % (100 * i // len(lines)), flush=True)
            self.t.send('XEOF\n')
        finally:
            self.t.s.settimeout(old or 0.4)
        time.sleep(0.4)
        self.drain(0.8, 15)
        return len(hx)


def decode_printf(dev, hexpath, outpath):
    """Fallback decoder using only BusyBox builtins (slow, ~2 KB/s)."""
    dev.t.send(": > %s; sed 's/../\\\\x&/g' %s | while IFS= read -r l; do "
               "printf \"$l\" >> %s; done\n" % (outpath, hexpath, outpath))
    return dev.drain(1.5, 300)


def ensure_helper(dev, quiet=False):
    have = dev.sh('test -x %s && echo H""ELPER_OK' % HELPER_REMOTE)
    if 'HELPER_OK' in have:
        return True
    if not os.path.exists(HELPER_LOCAL):
        return False
    with open(HELPER_LOCAL, 'rb') as f:
        hb = f.read()
    if not quiet:
        print('  installing unhex helper (%d bytes) ...' % len(hb), flush=True)
    dev.write_hex(hb, '/var/u.hex')
    dev.sh('chmod 755 %s' % HELPER_REMOTE, total=20)
    out = decode_printf(dev, '/var/u.hex', HELPER_REMOTE)
    got = last_int(dev.sh('wc -c < %s' % HELPER_REMOTE))
    dev.sh('rm -f /var/u.hex')
    if got != len(hb):
        print('  helper size mismatch: %r != %d' % (got, len(hb)), file=sys.stderr)
        return False
    dev.sh('chmod 755 %s' % HELPER_REMOTE)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('host')
    ap.add_argument('local')
    ap.add_argument('remote', nargs='?')
    ap.add_argument('--user', default='admin')
    ap.add_argument('--password', default='admin')
    ap.add_argument('--gzip', dest='gzip', action='store_true', default=None)
    ap.add_argument('--no-gzip', dest='gzip', action='store_false')
    ap.add_argument('--gzip-threshold', type=int, default=200 * 1024)
    ap.add_argument('--mode', default='755', help='chmod after upload')
    args = ap.parse_args()

    with open(args.local, 'rb') as f:
        raw = f.read()
    remote = args.remote or ('/tmp/' + os.path.basename(args.local))

    use_gzip = args.gzip if args.gzip is not None else len(raw) >= args.gzip_threshold
    payload = raw
    if use_gzip:
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as gz:
            gz.write(raw)
        payload = buf.getvalue()

    print('push %s -> %s' % (args.local, remote))
    print('  raw=%d  payload=%d  gzip=%s  fnv=%08x'
          % (len(raw), len(payload), use_gzip, fnv1a(payload)), flush=True)

    t0 = time.time()
    dev = Dev(args.host, args.user, args.password)

    # create the target directory (telnet-only device, no scp)
    dev.sh('mkdir -p %s' % remote.rsplit('/', 1)[0] or '/tmp')

    if not ensure_helper(dev):
        print('  unhex helper unavailable, using slow shell decoder', file=sys.stderr)

    hexpath = '/var/p.hex'
    print('  uploading hex (%d chars) ...' % (len(payload) * 2), flush=True)
    dev.write_hex(payload, hexpath)

    tmp = remote + '.part'
    out = dev.sh('test -x %s && echo H""AVE' % HELPER_REMOTE)
    if 'HAVE' in out:
        res = dev.sh('%s %s %s' % (HELPER_REMOTE, hexpath, tmp), idle=1.0, total=180)
        m = re.search(r'unhex:\s*(\d+)\s*bytes\s*fnv=([0-9a-f]{8})', res)
        if not m:
            print('  decoder output not understood:\n%s' % res[-400:], file=sys.stderr)
            return 1
        print('  %s bytes, fnv=%s' % (m.group(1), m.group(2)))
        if int(m.group(2), 16) != fnv1a(payload):
            dev.sh('rm -f %s' % hexpath)
            print('  FNV MISMATCH: %s != %08x' % (m.group(2), fnv1a(payload)), file=sys.stderr)
            return 1
    else:
        decode_printf(dev, hexpath, tmp)

    dev.sh('rm -f %s' % hexpath)

    if use_gzip:
        dev.sh('gzip -d -c %s > %s && rm -f %s' % (tmp, remote, tmp), idle=1.0, total=120)
    else:
        dev.sh('mv %s %s' % (tmp, remote))

    size = last_int(dev.sh('wc -c < %s' % remote))
    if size != len(raw):
        print('  SIZE MISMATCH: device=%d local=%d' % (size, len(raw)), file=sys.stderr)
        return 1

    dev.sh('chmod %s %s' % (args.mode, remote))
    print('  ok: %d bytes on device in %.1fs' % (size, time.time() - t0))
    dev.t.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())



