"""What stands in the world (buildings, rocks, trees) by the server's own collision files: things(folder, map) -> name, lo, hi in world x, y, z.
Model files hold their vertices: model(folder, name)."""
import glob, os, struct
MID = 0.5 * 64 * 533.33333333
def things(folder, m):
    out = {}
    for p in glob.glob(os.path.join(folder, '%03d_*.vmtile' % m)):
        b = open(p, 'rb').read(); n, = struct.unpack_from('<I', b, 8); o = 12
        for _ in range(n):
            flags, adt, uid = struct.unpack_from('<IHI', b, o); o += 10
            v = struct.unpack_from('<7f', b, o); o += 28; bound = None
            if flags & 4: bound = struct.unpack_from('<6f', b, o); o += 24
            k, = struct.unpack_from('<I', b, o); o += 4; name = b[o:o + k].decode('latin1'); o += k + 4
            pos = (MID - v[0], MID - v[1], v[2]); lo, hi = (pos, pos) if not bound else ((MID - bound[3], MID - bound[4], bound[2]), (MID - bound[0], MID - bound[1], bound[5]))
            out[uid, name] = dict(name=name, pos=pos, rot=v[3:6], size=v[6], lo=lo, hi=hi)
    return list(out.values())
if __name__ == '__main__':
    import sys, math
    f, m, x, y, r = sys.argv[1], int(sys.argv[2]), *map(float, sys.argv[3:6])
    for t in things(f, m):
        d = max(max(t['lo'][0] - x, x - t['hi'][0], 0), max(t['lo'][1] - y, y - t['hi'][1], 0))
        if d < r: print('%5.1f %-44s' % (d, t['name']), [round(q) for q in t['lo']], [round(q) for q in t['hi']])
