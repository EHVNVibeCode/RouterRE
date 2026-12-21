import os, sys
base = r'Z:\VMShare\Router\analysis'
d = open(os.path.join(base, 'mtd8_patched.bin'), 'rb').read()
off = 0x103c308
node = d[off:off + 188]
open(os.path.join(base, 'tools', 'inittab_node.bin'), 'wb').write(node)
print('node len', len(node))
print(node.hex())
