import os

pats = [b'versioninfo', b'bootPara', b'bootpara', b'bootflag', b'boot_flag',
        b'bootcount', b'boot_count', b'fw_setenv', b'1AA0000', b'38A0000',
        b'0xaf ', b'mtd2', b'bakbank', b'bank', b'rootfs1', b'rootfs2',
        b'V9.2.0P4', b'kernel1', b'kernel2']
root = r'Z:\VMShare\Router\analysis\rootfs'
hits = {}
for dirpath, _, files in os.walk(root):
    for fn in files:
        p = os.path.join(dirpath, fn)
        try:
            b = open(p, 'rb').read()
        except Exception:
            continue
        for pat in pats:
            i = b.find(pat)
            if i >= 0:
                hits.setdefault(pat, []).append((os.path.relpath(p, root), i))
for pat in pats:
    lst = hits.get(pat, [])
    print('%-12s %d hits' % (pat.decode('latin1'), len(lst)))
    for f, i in lst[:20]:
        print('    %s @0x%x' % (f, i))
