#!/usr/bin/env python3
"""Thu cac key type-3 tren file defcfg_default_auto_cfg.bin."""
import sys

sys.path.insert(0, r'Z:\VMShare\Router\zte-config-utility-viettel')
from zcu.xcryptors import CBCXcryptor  # noqa: E402
from zcu.zte import read_payload_type  # noqa: E402

F = r'Z:\VMShare\Router\HV3601P\analysis\out\fetched\defcfg_default_auto_cfg.bin'
cands = [
    'HV3601P', 'HV3601P V9.2', 'HV3601P_V9.2', 'HV3601P V9.2.0P3_VN1',
    'HV3601P V9.2.0P4_VN1', 'PTC_HV3601P_VT', 'PTC_HV3601P_VT_2',
    'H3601P', 'ZTE HV3601P', 'ZXHN HV3601P', 'H3601P V9.2',
    'V9.2.1', '9C6F52',
]
for k in cands:
    try:
        x = CBCXcryptor()
        x.set_key(k, k)
        with open(F, 'rb') as f:
            f.seek(60)
            out = x.decrypt(f)
        t = read_payload_type(out, raise_on_error=False)
        print('%-30s -> %s' % (k, t))
        if t is not None:
            out.seek(0)
            open(F + '.dec.bin', 'wb').write(out.read())
            print('SAVED dec.bin')
            break
    except Exception as e:
        print('%-30s -> ERR %s' % (k, e))
