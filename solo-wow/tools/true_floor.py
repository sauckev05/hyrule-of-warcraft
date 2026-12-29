"""The real floor's height, from the server's terrain (data/maps) and collision models (data/vmaps). The path files (data/mmaps) that the
planners search are only a rough copy, up to 0.7 yards too high: people are set on the real floor by the client, furniture is not, so
whatever is planned on the path files gets its height here (found 2026-12-29: a card player sat 0.65 yards below his chair).
floors(data, map, x, y) -> every floor's height there, lowest first."""
import math, os, struct
import numpy as np
import vmap_things as VT
_T, _M, _S = {}, {}, {}
def terrain(data, m, x, y):
    f = os.path.join(data, 'maps', '%03d%02d%02d.map' % (m, int(32 - x / 533.33333), int(32 - y / 533.33333)))
    if f not in _T:
        if not os.path.exists(f):
            if m == 429: return None                        # one single building, no ground
            raise SystemExit('needs ' + f)
        b = open(f, 'rb').read(); ao, asz, ho, hs, lo, ls, hoo, hos = struct.unpack_from('<8I', b, 8); four, fl, lo_, hi_ = struct.unpack_from('<4sIff', b, ho); assert four == b'MHGT', four; o = ho + 16
        if fl & 1: V9 = np.full((129, 129), lo_); V8 = np.full((128, 128), lo_)
        else:
            t, k = ('<u2', (hi_ - lo_) / 65535) if fl & 2 else ('u1', (hi_ - lo_) / 255) if fl & 4 else ('<f4', None); n = np.dtype(t).itemsize
            V9 = np.frombuffer(b, t, 129 * 129, o).reshape(129, 129).astype(float); V8 = np.frombuffer(b, t, 128 * 128, o + n * 129 * 129).reshape(128, 128).astype(float)
            if k is not None: V9, V8 = V9 * k + lo_, V8 * k + lo_
        _T[f] = V9, V8, np.frombuffer(b, '<u2', hos // 2, hoo) if hos else None
    V9, V8, holes = _T[f]; u, v = 128 * (32 - x / 533.33333333), 128 * (32 - y / 533.33333333); i, j = int(u) & 127, int(v) & 127; u -= int(u); v -= int(v)
    if holes is not None and len(holes) >= 256 and holes[(i // 8) * 16 + j // 8] >> ((i % 8 // 2) * 4 + (j % 8 // 2)) & 1: return None
    h1, h2, h3, h4, h5 = V9[i, j], V9[i + 1, j], V9[i, j + 1], V9[i + 1, j + 1], 2 * V8[i, j]
    if u + v < 1: a, b, c = (h2 - h1, h5 - h1 - h2, h1) if u > v else (h5 - h1 - h3, h3 - h1, h1)
    else: a, b, c = (h2 + h4 - h5, h4 - h2, h5 - h4) if u > v else (h4 - h3, h3 + h4 - h5, h5 - h4)
    return a * u + b * v + c
def model(data, name):
    if name not in _M:
        b = open(os.path.join(data, 'vmaps', name + '.vmo'), 'rb').read(); o = 0; V, F, k = [], [], 0
        while True:
            o = b.find(b'VERT', o)
            if o < 0: break
            n, = struct.unpack_from('<I', b, o + 8); v = np.frombuffer(b, '<f4', n * 3, o + 12).reshape(-1, 3); q = o + 12 + n * 12
            if b[q:q + 4] == b'TRIM': c, = struct.unpack_from('<I', b, q + 8); F.append(np.frombuffer(b, '<u4', c * 3, q + 12).reshape(-1, 3) + k); V.append(v); k += n; o = q + 12 + c * 12
            else: o = q
        _M[name] = np.concatenate(V).astype(float)[np.concatenate(F)] if V else np.zeros((0, 3, 3))
    return _M[name]
def _world(t, X):                                           # a model's corners -> world, as ModelInstance turns them
    rx, ry, rz = (math.radians(a) for a in t['rot']); c, s = math.cos, math.sin
    Rz = np.array([[c(ry), -s(ry), 0], [s(ry), c(ry), 0], [0, 0, 1]]); Ry = np.array([[c(rx), 0, s(rx)], [0, 1, 0], [-s(rx), 0, c(rx)]]); Rx = np.array([[1, 0, 0], [0, c(rz), -s(rz)], [0, s(rz), c(rz)]])
    p = X @ (Rz @ Ry @ Rx).T * t['size'] + (VT.MID - t['pos'][0], VT.MID - t['pos'][1], t['pos'][2]); return np.stack([VT.MID - p[..., 0], VT.MID - p[..., 1], p[..., 2]], -1)
_W = {}
def floors(data, m, x, y, zlo=-1e9, zhi=1e9):
    if m not in _S: _S[m] = VT.things(os.path.join(data, 'vmaps'), m)
    out = []; h = terrain(data, m, x, y)
    if h is not None: out.append(('terrain', h))
    for k, t in enumerate(_S[m]):
        if not (t['lo'][0] <= x <= t['hi'][0] and t['lo'][1] <= y <= t['hi'][1] and t['lo'][2] <= zhi and t['hi'][2] >= zlo and t['hi'][0] > t['lo'][0]): continue
        n = t['name'].rstrip('\0')
        if not os.path.exists(os.path.join(data, 'vmaps', n + '.vmo')): out.append(('needs ' + n, float('nan'))); continue
        if (m, k) not in _W: _W[m, k] = _world(t, model(data, n))
        W = _W[m, k]; a, b, c = W[:, 0], W[:, 1], W[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        with np.errstate(all='ignore'):
            u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
            ok = (abs(d) > 1e-9) & (u >= 0) & (v >= 0) & (u + v <= 1)
        out += [(n, float(z)) for z in u[ok] * a[ok, 2] + v[ok] * b[ok, 2] + (1 - u[ok] - v[ok]) * c[ok, 2]]
    return sorted(((n, z) for n, z in out if z != z or zlo <= z <= zhi), key=lambda q: q[1])
def floor(data, m, x, y, near, up=.8, down=3.):              # the one a person near this height stands on
    h = [z for _, z in floors(data, m, x, y, near - down, near + up) if z == z]
    if not h: raise SystemExit('no floor at %s %.1f %.1f' % (m, x, y))
    return h[-1]
if __name__ == '__main__':                                  # true_floor.py <server data folder>: puts the card tables on the real floor
    import json, sys
    C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content', 'card_tables.json'); L = json.load(open(C)); D = sys.argv[1]
    for t in L:
        c, s, m = math.cos(t['o']), math.sin(t['o']), t['map']; at = lambda f, l: floor(D, m, t['x'] + f * c - l * s, t['y'] + f * s + l * c, t.get('planned', t['z']))
        t.setdefault('planned', t['z']); legs = [at(f, l) for f in (-.5, .5) for l in (-.6, .6)]
        t['z'] = round(min(at(0, 0), sum(legs) / 4), 2); t['player'][2], t['free'][2], t['banner'] = (round(at(*q), 2) for q in ((-1.17, 0), (1.17, 0), (-1.25, 1.6)))
        print('%-8s %d  table %.2f (was %.2f)  chairs %.2f %.2f  legs over the floor %.2f to %.2f' % (t['kind'], t['rank'], t['z'], t['planned'], t['player'][2], t['free'][2], t['z'] - max(legs), t['z'] - min(legs)))
    json.dump(L, open(C, 'w'), indent=1)
