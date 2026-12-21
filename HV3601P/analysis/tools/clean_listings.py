import os, re
OUT = r"Z:\VMShare\Router\router_live"
bad = re.compile(r"(__M''K__|__MK__|/ #\s*$|2>/dev/null; echo)")

def load(p):
    with open(p, 'r', encoding='utf-8', errors='replace') as f:
        return f.read().replace('\r', '').split('\n')

# find listing
lines = [l.strip() for l in load(os.path.join(OUT, 'listing_find_raw.txt'))]
lines = [l for l in lines if l and not bad.search(l)]
uniq = sorted(set(lines))
with open(os.path.join(OUT, 'listing_find.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(uniq) + '\n')
print('find entries:', len(uniq))

# ls listing
lines = load(os.path.join(OUT, 'listing_ls_binlib.txt'))
lines = [l.rstrip() for l in lines if not bad.search(l)]
while lines and not lines[0].strip():
    lines.pop(0)
with open(os.path.join(OUT, 'listing_ls_binlib.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines).rstrip('\n') + '\n')
print('ls lines:', len(lines))
