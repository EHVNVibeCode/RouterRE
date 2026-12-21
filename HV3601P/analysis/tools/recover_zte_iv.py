#!/usr/bin/env python3
"""Khoi phuc IV that cua config.bin HV3601P tu key + plaintext header."""
import hashlib
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, r'Z:\VMShare\Router\zte-config-utility-viettel')
from Cryptodome.Cipher import AES  # noqa: E402
import zcu.zte as zte  # noqa: E402

BIN = Path(r'C:\Users\EHVN\Downloads\config(1).bin')
LP = 'U6z$P5yFKQ#zteEcxfFTYscsKAACQADk'
SN = 'ZTEEPTC10471980'
MAC = 'c0:49:43:5f:a6:77'
OUT = Path(r'Z:\VMShare\Router\HV3601P\analysis\out\fetched')

spec = importlib.util.spec_from_file_location(
    'zdecode', r'Z:\VMShare\Router\zte-config-utility-viettel\examples\decode.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

key = hashlib.sha256((LP + SN + 'Mcd5c46e').encode()).digest()
print('raw key ', key.hex())

with open(BIN, 'rb') as f:
    zte.read_header(f)
    zte.read_signature(f)
    zte.read_payload_type(f)  # consume 60-byte payload header
    args = SimpleNamespace(raw_key=None, raw_iv=None, try_all_known_keys=False)
    params = SimpleNamespace(mac=MAC, serial=SN, longPass=LP, signature='')
    res = mod.decode_payload_type_4(f, args, params)
    if res is None:
        raise SystemExit('decode failed')
    decrypted, _ = res
    decrypted.seek(0)
    plain = decrypted.read()

# ciphertext body starts at 0x48
data = BIN.read_bytes()
c0 = data[0x48:0x58]
d0 = AES.new(key, AES.MODE_ECB).decrypt(c0)
p0 = plain[:16]
iv = bytes(a ^ b for a, b in zip(d0, p0))
print('plaintext header[0:16]', p0.hex())
print('recovered raw IV      ', iv.hex())

# verify: CBC decrypt with recovered IV must reproduce plaintext and valid magic
body = data[0x48:]
p = AES.new(key, AES.MODE_CBC, iv).decrypt(body)
print('verify first 16B      ', p[:16].hex(),
      'MAGIC' if p[:4] == bytes.fromhex('01020304') else 'BAD')
print('verify full match     ', p[:6104] == plain[:6104])
(OUT / 'hv3601p_raw_key_hex.txt').write_text(key.hex() + '\n')
(OUT / 'hv3601p_raw_iv_hex.txt').write_text(iv.hex() + '\n')
