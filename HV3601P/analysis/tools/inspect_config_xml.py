#!/usr/bin/env python3
"""In cac bang/hang can sua trong config XML da giai ma."""
import re
import sys
import xml.etree.ElementTree as ET

p = sys.argv[1] if len(sys.argv) > 1 else (
    r'Z:\VMShare\Router\HV3601P\analysis\out\fetched\config_from_user.xml')
root = ET.parse(p).getroot()
for tbl in root.findall('Tbl'):
    name = tbl.get('name')
    if name in ('WIFI', 'PSK', 'DevAuthInfo', 'ETH', 'WLANRadio', 'TelnetCfg'):
        print('\n=== Tbl', name, 'RowCount', tbl.get('RowCount'))
        for row in tbl.findall('Row'):
            d = {dm.get('name'): dm.get('val') for dm in row.findall('DM')}
            keep = {k: v for k, v in d.items() if k in (
                'ViewName', 'Enable', 'ESSID', 'ESSIDPrefix', 'ESSIDSuffix',
                'KeyPassphrase', 'PreSharedKey', 'AppID', 'User', 'Pass',
                'MACAddress', 'IFName', 'AliasName', 'Band', 'Radio',
                'InstExist', 'Priority', 'AuthMode', 'EncrypType')}
            print(' row', row.get('No'), keep)
