"""Rebuild patch-V.MPQ from the installed one with every file manor_v2.py / build_passage_door.py changed or added.
python3 install_round2.py <installed patch-V.MPQ> <in dir (its contents)> <out dir> <new patch-V.MPQ>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')); import mpq
src, IN, OUT, dst = sys.argv[1:5]
a = mpq.Archive(src); names = [n for n in a.read('(listfile)').decode('latin1').split('\r\n') if n and n != '(listfile)']
files = {n: a.read(n) for n in names}; low = {n.lower(): n for n in names}
changed, added = [], []
for root, _, fs in os.walk(OUT):
    for f in fs:
        p = os.path.join(root, f); rel = os.path.relpath(p, OUT)
        if rel.split(os.sep)[0] not in ('World', 'DBFilesClient') or f.endswith('.png'): continue
        key = rel.replace(os.sep, '\\'); data = open(p, 'rb').read()
        if key.lower() in low:
            if files[low[key.lower()]] != data: files[low[key.lower()]] = data; changed.append(key)
        else: files[key] = data; added.append(key)
mpq.write_archive(dst, files)
b = mpq.Archive(dst)
for n, d in files.items(): assert b.read(n) == d, n
print('files %d: changed %d, added %d' % (len(files), len(changed), len(added)))
for k in changed + added: print('  ', '+' if k in added else '~', k)
