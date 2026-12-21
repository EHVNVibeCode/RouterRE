import os, sys

base = r'Z:\VMShare\Router\analysis'
node = open(os.path.join(base, 'tools', 'inittab_node.bin'), 'rb').read()
assert len(node) == 188, len(node)

PAGE = 2048
OFF = 0x103c800

page = node + b'\xff' * (PAGE - len(node))
out = os.path.join(base, 'tools', 'inittab_page.bin')
open(out, 'wb').write(page)
print('node   :', node.hex())
print('page   :', len(page), 'bytes ->', out)
print('offset : 0x%x (page aligned: %s)' % (OFF, OFF % PAGE == 0))
print('page head:', page[:24].hex())
print('page tail:', page[-16:].hex())
