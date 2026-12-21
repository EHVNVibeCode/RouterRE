#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TFTP server toi thieu (RRQ/octet) de day file len router qua UDP/69."""
import argparse
import os
import socket


def serve(root, host, port, verbose=True):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((host, port))

    def send(data, addr):
        try:
            s.sendto(data, addr)
            return True
        except OSError:
            return False

    def handle(pkt, addr):
        parts = pkt[2:].split(b'\x00')
        name = parts[0].decode('utf-8', 'replace')
        path = os.path.join(root, os.path.basename(name))
        try:
            with open(path, 'rb') as f:
                data = f.read()
        except FileNotFoundError:
            send(b'\x00\x05\x00\x02not found\x00', addr)
            return
        if verbose:
            print('RRQ %s (%d bytes) from %s' % (name, len(data), addr), flush=True)
        block = 1
        off = 0
        while True:
            chunk = data[off:off + 512]
            packet = b'\x00\x03' + block.to_bytes(2, 'big') + chunk
            ok = False
            for _ in range(10):
                if not send(packet, addr):
                    return
                s.settimeout(1.0)
                try:
                    ack, a2 = s.recvfrom(1024)
                except socket.timeout:
                    continue
                s.settimeout(None)
                if (a2 == addr and len(ack) >= 4
                        and ack[:2] == b'\x00\x04'
                        and int.from_bytes(ack[2:4], 'big') == block):
                    ok = True
                    break
            if not ok:
                if verbose:
                    print('  timeout block %d' % block, flush=True)
                return
            if len(chunk) < 512:
                if verbose:
                    print('  done %s' % name, flush=True)
                return
            off += 512
            block = (block + 1) & 0xFFFF
        s.settimeout(None)

    print('TFTP serving %s on %s:%d' % (root, host, port), flush=True)
    while True:
        s.settimeout(None)
        try:
            pkt, addr = s.recvfrom(2048)
        except KeyboardInterrupt:
            return
        except OSError:
            continue
        if len(pkt) >= 4 and pkt[:2] == b'\x00\x01':
            handle(pkt, addr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--host', default='0.0.0.0')
    ap.add_argument('--port', type=int, default=69)
    a = ap.parse_args()
    serve(a.root, a.host, a.port)
