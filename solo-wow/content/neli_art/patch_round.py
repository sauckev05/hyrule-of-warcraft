# Apply the model fixes (fix_brows, fix_twirl) to every Neli M2 inside a built patch-N.MPQ, and optionally swap in pages.
#   python3 patch_round.py <patch-N in> <out> [page.blp ...]
# Each page.blp given replaces the page of the same file name inside the archive (e.g. a good NeliNight_Glow.blp).
import sys, os, tempfile
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpq, fix_brows, fix_twirl

def main(src, dst, pages):
    arc = mpq.Archive(src); names = [n for n in arc.read('(listfile)').decode().split('\r\n') if n]; files = {n: arc.read(n) for n in names}
    tmp = tempfile.mkdtemp()
    for n in names:
        if n.lower().endswith('.m2'):
            a, b, c = (os.path.join(tmp, x) for x in ('a.m2', 'b.m2', 'c.m2')); open(a, 'wb').write(files[n])
            print(n); fix_brows.main(a, b); fix_twirl.main(b, c); files[n] = open(c, 'rb').read()
    for p in pages:
        base = os.path.basename(p).lower(); hit = [n for n in names if n.split('\\')[-1].lower() == base]
        for n in hit: files[n] = open(p, 'rb').read(); print('page', n)
        if not hit: print('NOT IN ARCHIVE', base)
    mpq.write_archive(dst, files); print('WROTE', dst, len(files))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
