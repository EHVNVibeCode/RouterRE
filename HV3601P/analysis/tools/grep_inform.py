import os, re, sys

root = r'Z:\VMShare\Router\analysis\rootfs'
pat = re.compile(rb'[ -~]{4,}')
hits = {}
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) > 40_000_000:
                continue
            d = open(p, 'rb').read()
        except Exception:
            continue
        for m in pat.finditer(d):
            s = m.group()
            if b'inform' in s.lower():
                hits.setdefault(s.decode('latin1'), set()).add(os.path.relpath(p, root))
for s, files in sorted(hits.items()):
    print(s[:130], '|', ','.join(sorted(files))[:160])
