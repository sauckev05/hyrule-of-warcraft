"""Valemont Manor: bring the main house (Guild House B, group 1) and Neli's wing (Guild House A, group 2) up out of the
ground. They were set so their entrance floors met the plateau, which left their furnished ground floors a storey
underground. Works on the installed files:
  - group 1 up GHB_DZ (its lowest living floor, the sunken parlour at 61.4, meets the plateau; the cellar stays below),
    group 2 up GHA_DZ (its lower floor meets the plateau);
  - group 0 (hall + passages): the two passages to those buildings ramp up to their (raised) doors; its pieces inside the
    buildings (fireplaces, banners, trims) go up with them; the old paving squares over the stairwells are removed;
  - the manor's doodads (furniture, lights, plants) in the buildings and passages follow the same rule;
  - terrain: holes in the four tiles near the buildings are redone (only the main house's cellar stairwell is open now),
    the ground under the buildings is set just below their lowest floors;
  - server height tiles: the heights under the buildings follow the terrain (the vmaps now give the floors);
  - coords.json / doors.json (Neli, her bed, the building-side doors) are moved, so build_valemont_sql.py rewrites 028.
    python3 elevation.py <in_dir> <out_dir>
in_dir: the installed patch-V contents (World/...) and server/000xxyy.map for the four tiles."""
import sys, os, json, struct, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import entrance as E, wmoread
from matplotlib.path import Path
from scipy.spatial import ConvexHull
CX, CY = E.CX, E.CY; T = E.T; UNIT = E.UNIT; PL = 69.95
GHB_DZ = 8.62                     # 61.38 (sunken parlour) -> 70.00; ground floor 63.04 -> 71.66; upper 70.31 -> 78.93; cellar 55.89 -> 64.51
GHA_DZ = 7.65                     # lower floor 62.39 -> 70.04; upper (Neli's bedroom) 70.06 -> 77.71
CORR = {1: dict(a=(31.2, 0.4), b=(77.8, 5.0), dz=GHB_DZ), 2: dict(a=(0.4, -30.6), b=(11.0, -65.5), dz=GHA_DZ)}
DIRW = 'World/wmo/Azeroth/Buildings/Valemont/'
TILES = ((33, 48), (34, 48), (33, 49), (34, 49))

def read_group(path):
    b = bytearray(open(path, 'rb').read()); off = 0
    while b[off:off + 4][::-1] != b'MOGP': off += 8 + struct.unpack_from('<I', b, off + 4)[0]
    end = off + 8 + struct.unpack_from('<I', b, off + 4)[0]; sub = {}; p = off + 8 + 0x44
    while p + 8 <= end:
        t2 = b[p:p + 4][::-1].decode('latin1'); m = struct.unpack_from('<I', b, p + 4)[0]; sub[t2] = (p + 8, m); p += 8 + m
    return b, off, sub
def arr(b, sub, t, dt, k): return np.frombuffer(bytes(b[sub[t][0]:sub[t][0] + sub[t][1]]), dt).reshape(-1, k).copy()
def put(b, sub, t, A): b[sub[t][0]:sub[t][0] + sub[t][1]] = A.tobytes()

DOORS = {1: ('Main House Door (hall)', 'Main House Door'), 2: ("Neli's Wing Door (hall)", "Neli's Wing Door")}
class Shapes:
    """where each building is and how high a point must go: on a building's own floor -> the building's lift; in the
    passage leading to it -> a ramp from the hall door (0) to the building's door (full); on its outer walls -> full"""
    def __init__(self, wdir):
        self.hull = {}; self.up = {}
        D = {d['name']: d for d in json.load(open(os.path.join(HERE, 'doors.json')))}
        self.door = {gi: (np.array([D[a]['x'] - CX, D[a]['y'] - CY]), np.array([D[b_]['x'] - CX, D[b_]['y'] - CY])) for gi, (a, b_) in DOORS.items()}
        for gi in (1, 2):
            b, off, sub = read_group(os.path.join(wdir, 'ValemontManor_%03d.wmo' % gi)); V = arr(b, sub, 'MOVT', '<f4', 3).astype(float)
            F = arr(b, sub, 'MOVI', '<u2', 3).astype(int); F = F[np.array([len(set(f)) == 3 for f in F])]; P = V[F]
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nz = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9)
            self.up[gi] = P[nz > 0.5]; self.hull[gi] = Path(V[ConvexHull(V[:, :2]).vertices, :2])
    def on_floor(self, gi, x, y, z):
        T_ = self.up[gi]; a, b, c = T_[:, 0], T_[:, 1], T_[:, 2]; v0 = b[:, :2] - a[:, :2]; v1 = c[:, :2] - a[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; den = np.where(np.abs(den) < 1e-9, 1e-9, den); out = np.zeros(len(x), bool)
        for i in range(len(x)):
            v2 = np.array([x[i], y[i]]) - a[:, :2]; u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den; v = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
            ok = (u >= -1e-3) & (v >= -1e-3) & (u + v <= 1 + 1e-3); zz = a[ok, 2] + u[ok] * (b[ok, 2] - a[ok, 2]) + v[ok] * (c[ok, 2] - a[ok, 2])
            out[i] = bool(((zz <= z[i] + 0.6) & (zz >= z[i] - 14.0)).any())
        return out
    def lift(self, x, y, z=None, facade=False):
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
        z = np.full(len(x), 70.3) if z is None else np.atleast_1d(np.asarray(z, float)); pts = np.c_[x, y]; out = np.zeros(len(x)); done = np.zeros(len(x), bool)
        hall = (np.abs(x) < 31.5) & (np.abs(y) < 31.5)
        for gi in (1, 2):
            dz = CORR[gi]['dz']; inh = self.hull[gi].contains_points(pts, radius=1e-6)
            cand = np.where(inh & ~done)[0]
            if len(cand):
                f = self.on_floor(gi, x[cand], y[cand], z[cand]); out[cand[f]] = dz; done[cand[f]] = True
            if facade:
                near = (self.hull[gi].contains_points(pts, radius=2.5) | self.hull[gi].contains_points(pts, radius=-2.5)) & (z > 70.6) & ~done & ~hall
                # (the passage's own walls near the house are handled by the ramp below)
        for gi in (1, 2):                      # anything below the plateau in or right by a building is that building's
            low = (z < 69.6) & ~done & ~hall & (self.hull[gi].contains_points(pts, radius=3.0) | self.hull[gi].contains_points(pts, radius=-3.0))
            out = np.where(low, CORR[gi]['dz'], out); done |= low
        for gi in (1, 2):
            dz = CORR[gi]['dz']; h_, d_ = self.door[gi]; L = np.linalg.norm(d_ - h_)
            dh = np.linalg.norm(pts - h_, axis=1); dd = np.linalg.norm(pts - d_, axis=1)
            band = (dh + dd < L + 14.0) & ~done & ~hall
            t = dh / (dh + dd + 1e-9); s = np.clip((t - 0.08) / (0.90 - 0.08), 0, 1); s = s * s * (3 - 2 * s)
            # the passage's walls stand on the ground: their feet stay, everything 4 yd up and higher rises with the ramp
            k = np.clip((z - 70.3) / 4.0, 0, 1) if STRETCH else 1.0
            out = np.where(band, dz * s * k, out); done |= band
        if facade:
            for gi in (1, 2):
                near = (self.hull[gi].contains_points(pts, radius=2.5) | self.hull[gi].contains_points(pts, radius=-2.5)) & (z > 70.6) & ~done & ~hall
                out = np.where(near, CORR[gi]['dz'], out); done |= near
        return out

def edit_wmo(IN, OUT, S):
    os.makedirs(os.path.join(OUT, DIRW), exist_ok=True)
    boxes = {}
    for gi in (0, 1, 2):
        src = os.path.join(IN, DIRW, 'ValemontManor_%03d.wmo' % gi); b, off, sub = read_group(src)
        V = arr(b, sub, 'MOVT', '<f4', 3); F = arr(b, sub, 'MOVI', '<u2', 3).astype(int); M = arr(b, sub, 'MOPY', 'u1', 2)[:, 1]
        if gi in (1, 2): V[:, 2] += CORR[gi]['dz']; note = '+%.2f' % CORR[gi]['dz']
        else:
            # the paving squares laid over the old stairwells (0.5 yd squares at ground height inside the buildings) go
            P = V[F]; A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; cz = P[:, :, 2].mean(1); c = P.mean(1)
            inb = S.hull[1].contains_points(c[:, :2], radius=-2) | S.hull[2].contains_points(c[:, :2], radius=-2) | \
                  S.hull[1].contains_points(c[:, :2], radius=2) | S.hull[2].contains_points(c[:, :2], radius=2)
            patch = (M == 78) & (A < 0.2) & (cz > 69.8) & (cz < 70.1) & inb & (np.ptp(P[:, :, 2], axis=1) < 0.01)
            F[patch] = F[patch][:, :1]
            dz = S.lift(V[:, 0], V[:, 1], V[:, 2], facade=True); V[:, 2] += dz
            note = 'passages ramped, %d pieces lifted, %d paving squares removed' % (int((dz > 0.01).sum()), int(patch.sum()))
            put(b, sub, 'MOVI', F.astype('<u2'))
        put(b, sub, 'MOVT', V.astype('<f4'))
        Fk = F[np.array([len(set(f)) == 3 for f in F])]; Vu = V[np.unique(Fk.ravel())]
        lo, hi = Vu.min(0), Vu.max(0); struct.pack_into('<6f', b, off + 8 + 12, *lo, *hi); boxes[gi] = (lo, hi)
        mb = sub['MOBA']
        for i in range(mb[1] // 24):
            f = struct.unpack_from('<6hIHHHBB', b, mb[0] + i * 24); idx = F.ravel()[f[6]:f[6] + f[7]]
            if len(idx): struct.pack_into('<6h', b, mb[0] + i * 24, *np.floor(V[idx].min(0)).astype(int), *np.ceil(V[idx].max(0)).astype(int))
        open(os.path.join(OUT, DIRW, 'ValemontManor_%03d.wmo' % gi), 'wb').write(b); print('  group %d: %s' % (gi, note))
    # root: the group boxes (MOGI) and the whole manor's box (MOHD)
    rp = os.path.join(IN, DIRW, 'ValemontManor.wmo'); rb = bytearray(open(rp, 'rb').read()); off = 0; allb = None
    while off + 8 <= len(rb):
        tag = rb[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', rb, off + 4)[0]
        if tag == 'MOGI':
            for gi, (lo, hi) in boxes.items(): struct.pack_into('<6f', rb, off + 8 + gi * 32 + 4, *lo, *hi)
            allb = [struct.unpack_from('<6f', rb, off + 8 + gi * 32 + 4) for gi in range(n // 32)]
        if tag == 'MOHD': mohd = off + 8
        off += 8 + n
    A = np.array(allb); struct.pack_into('<6f', rb, mohd + 36, *A[:, :3].min(0), *A[:, 3:].max(0))
    open(os.path.join(OUT, DIRW, 'ValemontManor.wmo'), 'wb').write(rb)
    return A[:, :3].min(0), A[:, 3:].max(0)

def edit_adts(IN, OUT, S, bbox):
    lo, hi = bbox
    for tx, ty in TILES:
        name = 'World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty); b = open(os.path.join(IN, name), 'rb').read(); top = E.top_chunks(b)
        mddf = bytearray(next(p for t, p in top if t == 'MDDF')); modf = bytearray(next(p for t, p in top if t == 'MODF')); moved = 0
        for i in range(len(mddf) // 36):
            d = list(struct.unpack_from('<II3f3fHH', mddf, i * 36))
            if not (0x56A10000 <= d[1] < 0x56A20000): continue
            x, y = E.C - d[4] - CX, E.C - d[2] - CY; dz = float(S.lift([x], [y], [d[3]], facade=True)[0])
            if dz > 0.01: d[3] += dz; struct.pack_into('<II3f3fHH', mddf, i * 36, *d); moved += 1
        for i in range(len(modf) // 64):                       # the manor's extents (its root box grew)
            w = struct.unpack_from('<II', modf, i * 64)
            if w[1] == 0x56A10000:
                ex = list(struct.unpack_from('<6f', modf, i * 64 + 32)); ex[4] = max(ex[4], float(hi[2])); ex[1] = min(ex[1], float(lo[2]))
                struct.pack_into('<6f', modf, i * 64 + 32, *ex)
        out_m = []; holes_n = 0
        for t, p in top:
            if t != 'MCNK': continue
            ch = E.Chunk(E.chunk_bytes('MCNK', p)); X, Y = ch.points(); h = ch.heights()
            x, y = X - CX, Y - CY
            # ground under the buildings: just below their lowest floors (never above where it was)
            pts = np.c_[x, y]; under = S.hull[1].contains_points(pts, radius=-1.5) | S.hull[2].contains_points(pts, radius=-1.5)
            under = S.hull[1].contains_points(pts) | S.hull[2].contains_points(pts)
            hn = np.where(under, np.minimum(h, 69.7), h)
            if np.abs(hn - h).max() > 0.01: ch.set_heights(hn)
            # holes: none near the buildings except over the main house's cellar stairwell
            near = (abs(ch.wx - E.CHUNK / 2 - CX - 70) < 70 and abs(ch.wy - E.CHUNK / 2 - CY) < 60) or \
                   (abs(ch.wx - E.CHUNK / 2 - CX) < 45 and abs(ch.wy - E.CHUNK / 2 - CY + 75) < 50)
            if near:
                holes = 0
                for br in range(4):
                    for bc in range(4):
                        X0, Y0 = ch.wx - 2 * br * UNIT, ch.wy - 2 * bc * UNIT
                        if STAIR_BLOCK(X0 - CX, Y0 - CY): holes |= 1 << (br * 4 + bc)
                struct.pack_into('<H', ch.hdr, 0x3C, holes); holes_n += bin(holes).count('1')
            out_m.append(ch.bytes())
        newtop = {'MDDF': bytes(mddf), 'MODF': bytes(modf)}
        out = bytearray(); pos = {}; mi = 0; mpos = []
        for t, p in top:
            if t == 'MCNK': mpos.append((len(out), len(out_m[mi]))); out += out_m[mi]; mi += 1; continue
            pos[t] = len(out); out += E.chunk_bytes(t, newtop.get(t, p))
        mh = pos['MHDR'] + 8
        for k, tg in enumerate(['MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF']):
            struct.pack_into('<I', out, mh + 4 + 4 * k, pos[tg] - mh if tg in pos else 0)
        mc = pos['MCIN'] + 8
        for k, (o, n) in enumerate(mpos): struct.pack_into('<II', out, mc + 16 * k, o, n)
        os.makedirs(os.path.dirname(os.path.join(OUT, name)), exist_ok=True); open(os.path.join(OUT, name), 'wb').write(out)
        print('  %s: %d manor doodads moved, %d hole blocks' % (os.path.basename(name), moved, holes_n))

STAIR = None
STRETCH = True
def stair_blocks(IN):
    """2x2-cell terrain blocks to open: those holding the main house's cellar stairs (raised), fully inside the house"""
    global STAIR
    b, off, sub = read_group(os.path.join(IN, DIRW, 'ValemontManor_001.wmo'))
    V = arr(b, sub, 'MOVT', '<f4', 3).astype(float); V[:, 2] += GHB_DZ; F = arr(b, sub, 'MOVI', '<u2', 3).astype(int); P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / (2 * A + 1e-9); z = P[:, :, 2].mean(1)
    st = (nz > 0.7) & (z > 55.89 + GHB_DZ + 0.3) & (z < PL - 0.05); c = P[st].mean(1)[:, :2]
    hull = Path(V[ConvexHull(V[:, :2]).vertices, :2]); keys = set()
    for x, y in c:
        X, Y = x + CX, y + CY; keys.add((math.floor((-8533.3333 - X) / (2 * UNIT)), math.floor((-533.3333 - Y) / (2 * UNIT))))
    r0, r1 = min(k[0] for k in keys), max(k[0] for k in keys); c0, c1 = min(k[1] for k in keys), max(k[1] for k in keys)
    ok = set()
    for r in range(r0, r1 + 1):
        for cc in range(c0, c1 + 1):
            X0 = -8533.3333 - r * 2 * UNIT - CX; Y0 = -533.3333 - cc * 2 * UNIT - CY
            pts = [(X0 - a * 2 * UNIT / 6, Y0 - q * 2 * UNIT / 6) for a in range(7) for q in range(7)]
            if all(hull.contains_point(p) for p in pts): ok.add((round(X0, 2), round(Y0, 2)))
    STAIR = ok; print('  cellar stairwell: %d terrain blocks open' % len(ok)); return ok
def STAIR_BLOCK(x0, y0): return (round(x0, 2), round(y0, 2)) in STAIR

def edit_maps(IN, OUT, S):
    for tx, ty in TILES:
        n = '000%02d%02d.map' % (ty, tx); b = bytearray(open(os.path.join(IN, 'server', n), 'rb').read())
        magic, ver, ao, asz, ho, hsz, lo_, lsz, hoo, hos = struct.unpack_from('<4s4s8I', b, 0)
        fc, fl, gh, gm = struct.unpack_from('<4sIff', b, ho); assert fl & 2 and not fl & 1
        o9 = ho + 16; o8 = o9 + 129 * 129 * 2; XT, YT = (32 - ty) * T, (32 - tx) * T; ch = 0
        for o, nn, off in ((o9, 129, 0.0), (o8, 128, 0.5)):
            G = np.frombuffer(bytes(b[o:o + nn * nn * 2]), '<u2').reshape(nn, nn) * (gm - gh) / 65535 + gh
            ii, jj = np.mgrid[0:nn, 0:nn]; x = XT - (ii + off) * UNIT - CX; y = YT - (jj + off) * UNIT - CY
            pts = np.c_[x.ravel(), y.ravel()]; under = (S.hull[1].contains_points(pts) | S.hull[2].contains_points(pts)).reshape(nn, nn)
            N = np.where(under, PL, G); ch += int((np.abs(N - G) > 0.05).sum())
            b[o:o + nn * nn * 2] = np.clip(np.round((N - gh) / (gm - gh) * 65535), 0, 65535).astype('<u2').tobytes()
        os.makedirs(os.path.join(OUT, 'server'), exist_ok=True); open(os.path.join(OUT, 'server', n), 'wb').write(b)
        print('  map %s: %d points set to the plateau under the buildings' % (n, ch))

def edit_coords(S):
    C = json.load(open(os.path.join(HERE, 'coords.json'))); D = json.load(open(os.path.join(HERE, 'doors.json')))
    for k in ('neli', 'bed', 'bedside'):
        p = C[k]; p[2] += float(S.lift([p[0] - CX], [p[1] - CY])[0])
    for d in D: d['z'] += float(S.lift([d['x'] - CX], [d['y'] - CY], [d['z']], facade=True)[0])
    return C, D

def main(IN, OUT):
    S = Shapes(os.path.join(IN, DIRW)); stair_blocks(IN)
    bbox = edit_wmo(IN, OUT, S); edit_adts(IN, OUT, S, bbox); edit_maps(IN, OUT, S)
    C, D = edit_coords(S)
    json.dump(C, open(os.path.join(OUT, 'coords.json'), 'w')); json.dump(D, open(os.path.join(OUT, 'doors.json'), 'w'), indent=1)
    print('  Neli z %.2f, bed z %.2f; doors: %s' % (C['neli'][2], C['bed'][2], ', '.join('%s %.2f' % (d['name'], d['z']) for d in D)))

if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True); main(sys.argv[1], sys.argv[2])
