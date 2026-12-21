import os

base = r'Z:\VMShare\Router\analysis'
# pattern de nhan dien: 2048 byte = 0,1,2,...,255 lap lai
pat = bytes(range(256)) * 8
assert len(pat) == 2048
open(os.path.join(base, 'tools', 'pattern_page.bin'), 'wb').write(pat)
print('pattern written, len', len(pat))
