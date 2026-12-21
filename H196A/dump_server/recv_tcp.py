#!/usr/bin/env python3
"""Nhan du lieu dump tu router qua TCP va ghi ra file.

Su dung: python recv_tcp.py out.bin 9000 [expected_size]
"""
import socket
import sys
import time

out = sys.argv[1]
port = int(sys.argv[2])
expected = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(('0.0.0.0', port))
srv.listen(1)
print('listening on 0.0.0.0:%d -> %s' % (port, out), flush=True)
conn, addr = srv.accept()
print('connected from', addr, flush=True)

t0 = time.time()
total = 0
last_report = 0
with open(out, 'wb') as f:
    while True:
        d = conn.recv(65536)
        if not d:
            break
        f.write(d)
        total += len(d)
        if total - last_report >= 16 * 1024 * 1024:
            print('  %d / %d bytes (%.1f MB/s)' % (
                total, expected or 0, total / 1024 / 1024 / max(time.time() - t0, 0.001)), flush=True)
            last_report = total
conn.close()
srv.close()
print('DONE: %d bytes (0x%X) in %.1fs' % (total, total, time.time() - t0), flush=True)
if expected and total != expected:
    print('WARNING: expected %d, got %d (diff %d)' % (expected, total, expected - total), flush=True)
