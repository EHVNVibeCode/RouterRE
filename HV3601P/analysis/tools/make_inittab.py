import os
base = r'Z:\VMShare\Router\analysis'
orig = open(os.path.join(base, 'rootfs', 'etc', 'inittab'), 'rb').read()
line = b'::once:/bin/sh /usercfg/boot.sh\n'
new = orig + line
out = os.path.join(base, 'tools', 'inittab_new')
open(out, 'wb').write(new)
print('orig len', len(orig))
print('line len', len(line))
print('new len', len(new))
print('orig=%r' % orig)
print('new=%r' % new)
