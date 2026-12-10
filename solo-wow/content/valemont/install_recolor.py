"""Rebuild patch-V.MPQ with the recoloured manor textures (recolor_exterior.py output) replacing the old VM_ ones.
python3 install_recolor.py <installed patch-V.MPQ> <dir with new VM_*.blp> <out patch-V.MPQ>"""
import sys, os, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')); import mpq
src, newdir, out = sys.argv[1:4]
a = mpq.Archive(src); names = [n for n in a.read('(listfile)').decode('latin1').split('\r\n') if n and n != '(listfile)']
files = {n: a.read(n) for n in names}
assert all(v is not None for v in files.values())
rep = 0
for p in glob.glob(os.path.join(newdir, 'VM_*.blp')):
    key = 'World\\wmo\\Azeroth\\Buildings\\Valemont\\' + os.path.basename(p)
    hit = [n for n in files if n.lower() == key.lower()]
    assert len(hit) == 1, key
    files[hit[0]] = open(p, 'rb').read(); rep += 1
mpq.write_archive(out, files)
b = mpq.Archive(out)
for n in names: assert b.read(n) == files[n], n
print('files', len(names), 'replaced', rep)
