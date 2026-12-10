"""Valemont Manor's way in (Dec 2026): the Plaguelands (Caer Darrow) stone bridge from the manor's gate to the little island
at the lake's outlet, an Elwynn wooden footbridge from that island to the west bank, and a cobbled road from there to the
main road, painted with the main road's own textures. Works on the INSTALLED files (patch-V's Azeroth_33_49.adt and
ValemontManor_000.wmo, and the server's 0004933.map), so the lost /tmp/wmo pipeline is not needed:
  - the old placeholder plank bridge (material 84 of group 0) is taken out of the manor WMO (its faces made degenerate);
  - both bridges are placed as WMOs (MWMO/MWID/MODF + MCRF refs) in tile 33_49;
  - terrain: a landing on the little island where the stone bridge comes down, a path over the island to the footbridge,
    pads at both footbridge ends, and the road's bed (cross-slope levelled, its profile smoothed);
  - textures: ElwynnCobbleStoneBase core with an ElwynnDirtBase2 edge, like the main road; ground-effect map updated;
  - doodads (trees, bushes, rocks) on the road, the landing and the paths are removed;
  - the server height tile gets the same terrain.
    python3 entrance.py <in_dir> <out_dir>
in_dir holds World/Maps/Azeroth/Azeroth_33_49.adt, World/wmo/Azeroth/Buildings/Valemont/ValemontManor_000.wmo and _007.wmo and
server/0004933.map; out_dir gets the same paths."""
import sys, os, struct, math, json, numpy as np
from scipy import ndimage
from scipy.interpolate import splprep, splev
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools')
import wmoread
T = 533.3333333; C = 32 * T; UNIT = T / 128; CHUNK = T / 16
TX, TY = 33, 49; XTOP, YTOP = (32 - TY) * T, (32 - TX) * T
CX, CY = -9124.162011439184, -1040.2726065515856          # the manor WMO's origin (= world offset of its local coords)
WATER = 65.45                                              # the lake's surface
WALK_Z = 70.0                                              # the manor's front walkway (group 0, material 78) at the gate
B = 'World\\wmo\\'
PLAGUE = B + 'Lorderon\\CollidableDoodads\\PlagueLandBridge\\PlaguelandsBridge.wmo'      # Caer Darrow's bridge
FOOT = B + 'Azeroth\\Collidable Doodads\\Elwynn\\FootBridge\\ElwynnFootbridge.wmo'
# placements: world position of the model origin and phi = the world direction its local +x points to (deg, X toward Y)
STONE = dict(path=PLAGUE, X=CX - 148.0 - 27.0, Y=CY, Z=WALK_Z - 12.9, phi=90.0, uid=0x56A20001)   # deck ends at local y=+-27, z 12.9
STONE_S = (STONE['X'] - 27.0, CY, WALK_Z)                  # where the stone bridge comes down on the little island
STONE_N = (CX - 148.0, CY, WALK_Z)                         # where it leaves the manor's gate
WOOD = None                                                # (the footbridge was dropped: the little island now joins the west bank)
DRIVE = [(CX - 42.0, CY), (CX - 148.0, CY)]                # the manor's drive: from the short gravel apron at the door to the bridge
MAIN_ROAD = (-9577.0, -900.0)                              # the top of the main road's bend, south-west of the lake
VIA = [(-9333.0, -1040.27), (-9339.0, -1040.27), (-9346.0, -1038.0), (-9356.0, -1023.0), (-9378.0, -1006.0), (-9420.0, -990.0), (-9475.0, -963.0), (-9530.0, -930.0)]
# the west channel between the little island and the west bank, filled from the lake's edge to where it meets the east channel
FILL = [(-9316.0, -995.0), (-9303.0, -1022.0), (-9322.0, -1036.0), (-9343.0, -1040.0), (-9360.0, -1046.0), (-9371.0, -1054.0),
        (-9383.0, -1049.0), (-9379.0, -1035.0), (-9369.0, -1023.0), (-9356.0, -1013.0), (-9340.0, -1005.0), (-9326.0, -997.0)]
FILL_SHORE = 5.0
COBBLE = 'Tileset\\Elwynn\\ElwynnCobbleStoneBase.blp'; DIRT = 'Tileset\\Elwynn\\ElwynnDirtBase2.blp'; GRASS = 'Tileset\\Elwynn\\ElwynnGrassBase.blp'
# the little island grows north (toward the manor) and a little east and west, so the stone bridge's whole foot stands on land
GROW = dict(X=-9321.0, Y=-1041.0, aX=17.5, aY=17.0, p=2.5, z=68.4, shore=6.0)
def grow_s(X, Y):
    """superellipse measure: < 1 inside the grown land"""
    dx = (np.asarray(X) - GROW['X']) / GROW['aX']; dy = (np.asarray(Y) - GROW['Y']) / GROW['aY']; th = np.arctan2(dy, dx)
    wob = 1 + 0.07 * np.sin(3 * th + 1.0) + 0.04 * np.sin(5 * th + 2.3)                # a natural, uneven shore
    return (np.abs(dx) ** GROW['p'] + np.abs(dy) ** GROW['p']) ** (1 / GROW['p']) / wob

def flat_model(path):
    r, g = wmoread.read(path); return wmoread.flat(r, g)
def place(p, V):
    a = math.radians(p['phi']); c, s = math.cos(a), math.sin(a)
    return np.c_[p['X'] + V[:, 0] * c - V[:, 1] * s, p['Y'] + V[:, 0] * s + V[:, 1] * c, V[:, 2] + p['Z']]
def adt_pos(X, Y, Z): return (C - Y, Z, C - X)

# ---------------------------------------------------------------- the route
class Terrain:
    def __init__(self, adt_bytes):
        from collections import namedtuple
        self.H = np.zeros((129, 129)); self.W = np.full((129, 129), -1e3)
        for o, n in mcnk_list(adt_bytes):
            h = adt_bytes[o + 8:o + 136]; ix, iy = struct.unpack_from('<II', h, 4); wz = struct.unpack_from('<f', h, 0x70)[0]
            ofsH = struct.unpack_from('<I', h, 0x14)[0]; hv = np.frombuffer(adt_bytes, '<f4', 145, o + ofsH + 8)
            self.H[iy * 8:iy * 8 + 9, ix * 8:ix * 8 + 9] = np.array([hv[r * 17:r * 17 + 9] for r in range(9)]) + wz
            ofsL, szL = struct.unpack_from('<II', h, 0x60)
            if szL > 8:
                p = o + ofsL + 8
                V = np.array([struct.unpack_from('<f', adt_bytes, p + 8 + i * 8 + 4)[0] for i in range(81)]).reshape(9, 9)
                V[V > 1e30] = -1e3; self.W[iy * 8:iy * 8 + 9, ix * 8:ix * 8 + 9] = V
    def rc(self, X, Y): return (XTOP - np.asarray(X)) / UNIT, (YTOP - np.asarray(Y)) / UNIT
    def h(self, X, Y):
        r, c = self.rc(X, Y); return ndimage.map_coordinates(self.H, [np.atleast_1d(r), np.atleast_1d(c)], order=1, mode='nearest')
    def w(self, X, Y):
        r, c = self.rc(X, Y); return ndimage.map_coordinates(self.W, [np.atleast_1d(r), np.atleast_1d(c)], order=0, mode='nearest')

def plan_road(ter, A, Bp, via=()):
    pts = [A] + list(via) + [Bp]; legs = [plan_leg(ter, a, b) for a, b in zip(pts, pts[1:])]
    P = np.vstack([legs[0]] + [l[1:] for l in legs[1:]])
    tck, _ = splprep([P[:, 0], P[:, 1]], s=len(P) * 10); x, y = splev(np.linspace(0, 1, 300), tck)
    return np.c_[x, y]

def plan_leg(ter, A, Bp):
    """least-effort line over the ground (2 yd grid): slope and steps cost, water is all but closed"""
    import heapq
    S = 2.0; X0, X1 = max(A[0], Bp[0]) + 50, min(A[0], Bp[0]) - 50; Y0, Y1 = max(A[1], Bp[1]) + 50, min(A[1], Bp[1]) - 50
    xs = np.arange(X0, X1, -S); ys = np.arange(Y0, Y1, -S); XX, YY = np.meshgrid(xs, ys, indexing='ij')
    h = ter.h(XX.ravel(), YY.ravel()).reshape(XX.shape); wet = ter.w(XX.ravel(), YY.ravel()).reshape(XX.shape) > h - 0.3
    gy, gx = np.gradient(h, S); cost = 1 + 40 * (gx ** 2 + gy ** 2) + np.where(ndimage.binary_dilation(wet, iterations=3), 400, 0)
    idx = lambda P: (int(round((X0 - P[0]) / S)), int(round((Y0 - P[1]) / S)))
    si, gi = idx(A), idx(Bp); dist = np.full(h.shape, np.inf); dist[si] = 0; prev = {}; pq = [(0.0, si)]
    nb = [(a, b) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2) if (a or b) and math.gcd(abs(a), abs(b)) == 1]
    while pq:
        dd, u = heapq.heappop(pq)
        if u == gi: break
        if dd > dist[u]: continue
        for a, b in nb:
            v = (u[0] + a, u[1] + b)
            if not (0 <= v[0] < h.shape[0] and 0 <= v[1] < h.shape[1]): continue
            L = math.hypot(a, b) * S; dz = abs(h[v] - h[u]) / L
            nd = dd + L * 0.5 * (cost[u] + cost[v]) * (1 + 30 * dz * dz)
            if nd < dist[v]: dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    p = [gi]
    while p[-1] != si: p.append(prev[p[-1]])
    return np.array([(X0 - i * S, Y0 - j * S) for i, j in p[::-1]])

def poly_sdf(poly, X, Y):
    """signed distance to a polygon (negative inside)"""
    from matplotlib.path import Path
    P = np.c_[np.ravel(X), np.ravel(Y)]; V = np.asarray(poly); d = np.full(len(P), np.inf)
    for i in range(len(V)):
        a_, b_ = V[i], V[(i + 1) % len(V)]; v = b_ - a_; t = np.clip(((P - a_) @ v) / (v @ v), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a_ + t[:, None] * v), axis=1))
    ins = Path(V).contains_points(P); return np.where(ins, -d, d).reshape(np.shape(X))

def fill_field(ter):
    """ground height for the filled channel: the dry land round it carried smoothly across, kept above the water"""
    S = 1.0; X0, X1 = max(p[0] for p in FILL) + 25, min(p[0] for p in FILL) - 25; Y0, Y1 = max(p[1] for p in FILL) + 25, min(p[1] for p in FILL) - 25
    xs = np.arange(X0, X1, -S); ys = np.arange(Y0, Y1, -S); XX, YY = np.meshgrid(xs, ys, indexing='ij')
    h = ter.h(XX.ravel(), YY.ravel()).reshape(XX.shape); w = ter.w(XX.ravel(), YY.ravel()).reshape(XX.shape)
    h = grow_height(XX, YY, h)
    dry = (h > w + 0.4).astype(float); out = poly_sdf(FILL, XX, YY) > 0; dry *= out
    num = ndimage.gaussian_filter(h * dry, 7); den = ndimage.gaussian_filter(dry, 7); F = num / np.maximum(den, 1e-6)
    wl = ndimage.maximum_filter(np.where(w > -100, w, -1e3), size=13); F = np.maximum(F, wl + 0.8)
    return dict(X0=X0, Y0=Y0, S=S, F=F)
def fill_at(FF, X, Y):
    r = (FF['X0'] - np.asarray(X)) / FF['S']; c = (FF['Y0'] - np.asarray(Y)) / FF['S']
    return ndimage.map_coordinates(FF['F'], [np.atleast_1d(r).ravel(), np.atleast_1d(c).ravel()], order=1, mode='nearest').reshape(np.shape(X))

def grow_height(X, Y, h0):
    sv = grow_s(X, Y); edge = (sv - 1.0) * min(GROW['aX'], GROW['aY'])            # ~ yards outside the outline
    wg = np.clip(1 - edge / GROW['shore'], 0, 1); wg = wg * wg * (3 - 2 * wg)
    return np.maximum(h0, h0 * (1 - wg) + GROW['z'] * wg)
def base_height(R, X, Y, h0):
    """the land itself: the grown island and the filled channel (before roads)"""
    X = np.asarray(X, float); Y = np.asarray(Y, float); out = grow_height(X, Y, np.asarray(h0, float))
    sd = poly_sdf(FILL, X, Y); wf = np.clip(1 - sd / FILL_SHORE, 0, 1); wf = wf * wf * (3 - 2 * wf)
    if (wf > 0).any(): out = np.maximum(out, out * (1 - wf) + fill_at(R['fill'], X, Y) * wf)
    return out

def route(ter):
    """centre lines walked on: the road (stone bridge's island end -> main road) and the manor's drive (door -> bridge),
    each point with the height the ground should have there"""
    R = dict(fill=fill_field(ter))
    K = np.array([STONE_S[:2]] + VIA + [(MAIN_ROAD[0] + 6.0, MAIN_ROAD[1] - 4.0), MAIN_ROAD])
    tck, _ = splprep([K[:, 0], K[:, 1]], s=1.0, k=3); x, y = splev(np.linspace(0, 1, 320), tck); road = np.c_[x, y]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(road, axis=0), axis=1))]
    hr = base_height(R, road[:, 0], road[:, 1], ter.h(road[:, 0], road[:, 1]))
    # profile: the ground smoothed along the road (25 yd), leaving the bridge at its deck height
    u = np.arange(0, L[-1], 1.0); hu = np.interp(u, L, hr); hs = ndimage.gaussian_filter1d(hu, 12, mode='nearest')
    t0 = np.clip(1 - u / 40.0, 0, 1); t0 = t0 * t0 * (3 - 2 * t0); hs = hs * (1 - t0) + STONE_S[2] * t0
    t1 = np.clip(1 - (L[-1] - u) / 15.0, 0, 1); hs = hs * (1 - t1) + hu * t1                # end flush with the main road
    zr = np.interp(L, u, hs)
    drive = np.array(DRIVE); zd = np.array([69.95, WALK_Z])
    # where the new land is, and how far each point of it is from open water once it is built (for grass and shores)
    FF = R['fill']; F = FF['F']; n0, n1 = F.shape
    XX = FF['X0'] - np.arange(n0)[:, None] * FF['S'] + 0 * np.arange(n1)[None, :]; YY = FF['Y0'] - np.arange(n1)[None, :] * FF['S'] + 0 * XX
    hb = base_height(R, XX, YY, ter.h(XX.ravel(), YY.ravel()).reshape(XX.shape)); wv = ter.w(XX.ravel(), YY.ravel()).reshape(XX.shape)
    wet = wv > hb; R['shore'] = dict(X0=FF['X0'], Y0=FF['Y0'], S=FF['S'], F=ndimage.distance_transform_edt(~wet) * FF['S'])
    R.update(road=road, zroad=zr, island=drive, zisland=zd); return R

def nearest_on(path, z, X, Y):
    """distance to a polyline and the interpolated z there, vectorised over points"""
    P = np.c_[np.ravel(X), np.ravel(Y)]; best = np.full(len(P), np.inf); bz = np.zeros(len(P))
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]; v = b - a; L2 = max(v @ v, 1e-9)
        t = np.clip(((P - a) @ v) / L2, 0, 1); q = a + t[:, None] * v; d = np.linalg.norm(P - q, axis=1)
        m = d < best; best[m] = d[m]; bz[m] = z[i] + t[m] * (z[i + 1] - z[i])
    return best.reshape(np.shape(X)), bz.reshape(np.shape(X))

def new_height(R, X, Y, h0):
    X = np.asarray(X, float); Y = np.asarray(Y, float); out = base_height(R, X, Y, h0)
    d, z = nearest_on(R['road'], R['zroad'], X, Y)
    wgt = np.clip((11.0 - d) / 6.0, 0, 1); wgt = wgt * wgt * (3 - 2 * wgt)                   # full inside 5 yd, gone at 11
    out = out * (1 - wgt) + (z - 0.05) * wgt
    d2, z2 = nearest_on(R['island'], R['zisland'], X, Y)
    w2 = np.clip((11.0 - d2) / 5.0, 0, 1); w2 = w2 * w2 * (3 - 2 * w2)
    out = out * (1 - w2) + (z2 - 0.05) * w2
    # pads: the stone bridge's two feet
    for (px, py, pz), r in ((STONE_S, 9.5), (STONE_N, 9.0)):
        dd = np.hypot(X - px, Y - py); wp = np.clip((r + 4.0 - dd) / 4.0, 0, 1); wp = wp * wp * (3 - 2 * wp)
        out = out * (1 - wp) + (pz - 0.05) * wp
    return out

def road_masks(R, X, Y, seed=7):
    """cobble, dirt and grass weights (0..1) at ground points"""
    d, _ = nearest_on(R['road'], R['zroad'], X, Y); d2, _ = nearest_on(R['island'], R['zisland'], X, Y)
    # edge wobble: smooth noise that wraps seamlessly (a plain lookup jumped where its index wrapped round, putting a
    # step in the road's edges every 91 yards)
    rng = np.random.default_rng(seed); n = ndimage.gaussian_filter(rng.standard_normal((64, 64)), 3, mode='wrap'); n *= 0.6 / n.std()
    jit = ndimage.map_coordinates(n, [np.ravel(np.asarray(X, float) * 0.7) % 64, np.ravel(np.asarray(Y, float) * 0.7) % 64], order=1, mode='grid-wrap').reshape(np.shape(X))
    dc = np.minimum(d, d2 - 0.6) + jit * 0.8                                                   # the drive a little wider
    cob = np.clip((4.6 - dc) / 1.6, 0, 1)
    dirt = np.clip((7.5 - dc) / 2.2, 0, 1) * (1 - cob) * 0.85
    # aprons at both bridge ends: as wide as the deck where it meets the ground, narrowing evenly to the road over 12 yd
    for (px, py, pz), out_dir in ((STONE_S, -1.0), (STONE_N, 1.0)):
        a = (np.asarray(X) - px) * out_dir; l = np.abs(np.asarray(Y) - py)
        t = np.clip(a / 12.0, 0, 1); hw = 8.6 - (8.6 - 4.6) * t * t * (3 - 2 * t)
        cp = np.clip((hw - l - jit * 0.4) / 1.4, 0, 1) * np.clip((a + 3.0) / 1.0, 0, 1) * np.clip((13.0 - a) / 1.0, 0, 1)
        cob = np.maximum(cob, cp); dirt = np.maximum(dirt * (1 - cp), np.clip((hw + 2.8 - l - jit * 0.4) / 2.0, 0, 1) * (1 - cob) * 0.85 * (a > -3) * (a < 13))
    # the new land (grown island, filled channel) and the old shores now inland: grass, with dirt along the water
    edge = np.minimum((grow_s(X, Y) - 1.0) * min(GROW['aX'], GROW['aY']), poly_sdf(FILL, X, Y))
    zone = np.clip((9.0 - edge) / 3.0, 0, 1)
    dw = fill_at(R['shore'], X, Y) + jit * 0.5                                              # yards to open water
    free = np.clip(1 - cob - dirt, 0, 1)
    shore = zone * np.clip((4.5 - dw) / 2.0, 0, 1) * free * 0.9
    grass = zone * np.clip((dw - 3.5) / 2.0, 0, 1) * free
    return cob, dirt + shore, grass

# ---------------------------------------------------------------- ADT plumbing
def mcnk_list(b):
    out = []; off = 0
    while off + 8 <= len(b):
        tag = b[off:off + 4]; n = struct.unpack_from('<I', b, off + 4)[0]
        if tag == b'KNCM': out.append((off, n))
        off += 8 + n
    return out
def top_chunks(b):
    out = []; off = 0
    while off + 8 <= len(b):
        tag = b[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', b, off + 4)[0]; out.append((tag, bytes(b[off + 8:off + 8 + n]))); off += 8 + n
    return out
def chunk_bytes(tag, payload): return tag[::-1].encode() + struct.pack('<I', len(payload)) + bytes(payload)
def strtab(blob):
    out = []; i = 0
    while i < len(blob):
        j = blob.find(b'\0', i)
        if j < 0: break
        out.append((i, blob[i:j].decode('latin1'))); i = j + 1
    return out

FIELDS = {'H': 0x14, 'N': 0x18, 'L': 0x1C, 'R': 0x20, 'A': 0x24, 'S': 0x2C, 'E': 0x58, 'Q': 0x60}
class Chunk:
    def __init__(self, blob):
        self.hdr = bytearray(blob[8:136]); self.seg = {}; offs = []
        for k, f in FIELDS.items():
            o = struct.unpack_from('<I', self.hdr, f)[0]
            if o: offs.append((o, k))
        offs.sort(); self.order = [k for _, k in offs]
        for i, (o, k) in enumerate(offs):
            end = offs[i + 1][0] if i + 1 < len(offs) else len(blob); self.seg[k] = bytearray(blob[o:end])
        self.ix, self.iy = struct.unpack_from('<II', self.hdr, 4); self.wx, self.wy, self.wz = struct.unpack_from('<3f', self.hdr, 0x68)
    def u32(self, f): return struct.unpack_from('<I', self.hdr, f)[0]
    def heights(self): return np.frombuffer(bytes(self.seg['H'][8:8 + 580]), '<f4').astype(float) + self.wz
    def set_heights(self, hn):
        self.seg['H'][8:8 + 580] = (np.asarray(hn) - self.wz).astype('<f4').tobytes()
        G = np.array([hn[r * 17 + c] for r in range(9) for c in range(9)]).reshape(9, 9)
        gX = np.zeros_like(G); gY = np.zeros_like(G)
        gX[1:-1] = (G[:-2] - G[2:]) / (2 * UNIT); gX[0] = (G[0] - G[1]) / UNIT; gX[-1] = (G[-2] - G[-1]) / UNIT
        gY[:, 1:-1] = (G[:, :-2] - G[:, 2:]) / (2 * UNIT); gY[:, 0] = (G[:, 0] - G[:, 1]) / UNIT; gY[:, -1] = (G[:, -2] - G[:, -1]) / UNIT
        NN = []
        for r in range(9):
            for c in range(9): NN.append((-gX[r, c], -gY[r, c], 1.0))
            if r < 8:
                for c in range(8): NN.append((-gX[r:r + 2, c:c + 2].mean(), -gY[r:r + 2, c:c + 2].mean(), 1.0))
        NN = np.array(NN); NN /= np.linalg.norm(NN, axis=1, keepdims=True)
        self.seg['N'][8:8 + 435] = np.clip(np.round(NN * 127), -127, 127).astype(np.int8).tobytes()
    def points(self):
        XS = []; YS = []
        for r in range(9):
            for c in range(9): XS.append(self.wx - r * UNIT); YS.append(self.wy - c * UNIT)
            if r < 8:
                for c in range(8): XS.append(self.wx - (r + 0.5) * UNIT); YS.append(self.wy - (c + 0.5) * UNIT)
        return np.array(XS), np.array(YS)
    def layers(self):
        L = self.seg['L']; n = self.u32(0x0C); lay = [list(struct.unpack_from('<4I', L, 8 + 16 * i)) for i in range(n)]
        A = self.seg['A']; al = []
        for t, fl, oa, eff in lay[1:]:
            raw = np.frombuffer(bytes(A[8 + oa:8 + oa + 2048]), 'u1').reshape(64, 32)
            a = np.zeros((64, 64)); a[:, 0::2] = raw & 15; a[:, 1::2] = raw >> 4; al.append(a / 15.0)
        return lay, al
    def set_layers(self, lay, al):
        self.seg['L'] = bytearray(chunk_bytes('MCLY', b''.join(struct.pack('<4I', *l) for l in lay)))
        payload = bytearray()
        for i, a in enumerate(al):
            q = np.clip(np.round(a * 15), 0, 15).astype(np.uint8); raw = (q[:, 0::2] | (q[:, 1::2] << 4)).astype(np.uint8)
            lay[i + 1][2] = len(payload); payload += raw.tobytes()
        self.seg['L'] = bytearray(chunk_bytes('MCLY', b''.join(struct.pack('<4I', *l) for l in lay)))
        self.seg['A'] = bytearray(chunk_bytes('MCAL', payload))
        struct.pack_into('<I', self.hdr, 0x0C, len(lay)); struct.pack_into('<I', self.hdr, 0x28, len(payload) + 8)
    def set_refs(self, dr, wr):
        self.seg['R'] = bytearray(chunk_bytes('MCRF', struct.pack('<%dI' % (len(dr) + len(wr)), *(dr + wr))))
        struct.pack_into('<I', self.hdr, 0x10, len(dr)); struct.pack_into('<I', self.hdr, 0x38, len(wr))
    def refs(self):
        nD, nW = self.u32(0x10), self.u32(0x38); r = struct.unpack_from('<%dI' % (nD + nW), self.seg['R'], 8); return list(r[:nD]), list(r[nD:])
    def bytes(self):
        body = bytearray(); off = 136
        for k in self.order:
            struct.pack_into('<I', self.hdr, FIELDS[k], off); off += len(self.seg[k]); body += self.seg[k]
        return b'KNCM' + struct.pack('<I', 128 + len(body)) + bytes(self.hdr) + bytes(body)

def wmo_extent(p):
    f = flat_model(p['path']); W = place(p, f['V']); return W.min(0), W.max(0)

def edit_adt(src, dst, R, ter):
    b = open(src, 'rb').read(); top = top_chunks(b); get = lambda t: next(p for tg, p in top if tg == t)
    mtex = [s for _, s in strtab(get('MTEX'))]
    mmdx = bytearray(get('MMDX')); mmid = list(struct.unpack('<%dI' % (len(get('MMID')) // 4), get('MMID')))
    mwmo = bytearray(get('MWMO')); mwid = list(struct.unpack('<%dI' % (len(get('MWID')) // 4), get('MWID')))
    mddf = get('MDDF'); modf = get('MODF'); names = dict(strtab(bytes(mmdx)))
    D = [list(struct.unpack_from('<II3f3fHH', mddf, i * 36)) for i in range(len(mddf) // 36)]
    W = [bytearray(modf[i * 64:(i + 1) * 64]) for i in range(len(modf) // 64)]
    # --- doodads on the road, the paths, the landing and under the bridges go ---
    ext = [wmo_extent(STONE)]
    keep = []; gone = []
    for d in D:
        X, Y = C - d[4], C - d[2]; s = d[8] / 1024.0
        dr_, _ = nearest_on(R['road'], R['zroad'], X, Y); di, _ = nearest_on(R['island'], R['zisland'], X, Y)
        on = min(float(dr_), float(di)) < 7.0 + 2.0 * s or np.hypot(X - STONE_S[0], Y - STONE_S[1]) < 12.0
        on = on or (grow_s(X, Y) < 1.25 and d[3] < WATER + 0.5)                     # water plants where the island now is
        for lo, hi in ext: on = on or (lo[0] - 2 < X < hi[0] + 2 and lo[1] - 2 < Y < hi[1] + 2)
        on = on or float(poly_sdf(FILL, X, Y)) < 3.0                                         # the filled channel (its waterfall too)
        if 0x56A10000 <= d[1] < 0x56A30000: on = False                                      # the manor's own trees, fountains, furniture
        keep.append(not on)
        if on: gone.append((names.get(mmid[d[0]], '?').split('\\')[-1], round(X, 1), round(Y, 1)))
    remap = {i: k for k, i in enumerate([i for i in range(len(D)) if keep[i]])}; D2 = [D[i] for i in range(len(D)) if keep[i]]
    print('  doodads removed: %d (%s)' % (len(gone), ', '.join(sorted(set(g[0] for g in gone)))))
    # --- the two bridges ---
    newW = []
    for p in (STONE,):
        o = len(mwmo); mwmo += p['path'].encode('latin1') + b'\0'; mwid.append(o)
        lo, hi = wmo_extent(p); corners = [adt_pos(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        cmin = np.min(corners, 0); cmax = np.max(corners, 0)
        W.append(bytearray(struct.pack('<II3f3f3f3fHHHH', len(mwid) - 1, p['uid'], *adt_pos(p['X'], p['Y'], p['Z']), 0.0, (p['phi'] + 180.0) % 360.0, 0.0,
                                       *cmin, *cmax, 0, 0, 0, 0)))
        newW.append((len(W) - 1, lo, hi))
    # --- chunks ---
    tc, td, tg_ = mtex.index(COBBLE), mtex.index(DIRT), mtex.index(GRASS); out_mcnk = []; nh = nt = 0
    for tg, p in top:
        if tg != 'MCNK': continue
        ch = Chunk(chunk_bytes('MCNK', p)); X, Y = ch.points()
        near = abs(ch.wx - CHUNK / 2 - STONE_S[0]) < 400 and abs(ch.wy - CHUNK / 2 - STONE_S[1]) < 400
        if near:
            h0 = ch.heights(); hn = new_height(R, X, Y, h0)
            if np.abs(hn - h0).max() > 0.01: ch.set_heights(hn); nh += 1
            # textures, per alpha texel
            r_, c_ = np.mgrid[0:64, 0:64]; TXX = ch.wx - (r_ + 0.5) * CHUNK / 64; TYY = ch.wy - (c_ + 0.5) * CHUNK / 64
            cob, dirt, grass = road_masks(R, TXX, TYY)
            if cob.max() > 0.02 or dirt.max() > 0.02 or grass.max() > 0.02:
                paint(ch, cob, dirt, grass, tc, td, tg_); nt += 1
        dr, wr = ch.refs(); dr = [remap[i] for i in dr if i in remap]
        for wi, lo, hi in newW:
            if lo[0] < ch.wx and hi[0] > ch.wx - CHUNK and lo[1] < ch.wy and hi[1] > ch.wy - CHUNK: wr.append(wi)
        ch.set_refs(dr, wr); out_mcnk.append(ch.bytes())
    newtop = {'MMDX': mmdx, 'MMID': struct.pack('<%dI' % len(mmid), *mmid), 'MWMO': mwmo, 'MWID': struct.pack('<%dI' % len(mwid), *mwid),
              'MDDF': b''.join(struct.pack('<II3f3fHH', *d) for d in D2), 'MODF': b''.join(bytes(w_) for w_ in W)}
    out = bytearray(); pos = {}; mi = 0; mcnk_pos = []
    for tg, p in top:
        if tg == 'MCNK': mcnk_pos.append((len(out), len(out_mcnk[mi]))); out += out_mcnk[mi]; mi += 1; continue
        pos[tg] = len(out); out += chunk_bytes(tg, newtop.get(tg, p))
    mh = pos['MHDR'] + 8
    for k, tg in enumerate(['MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF']):
        struct.pack_into('<I', out, mh + 4 + 4 * k, pos[tg] - mh if tg in pos else 0)
    mc = pos['MCIN'] + 8
    for k, (o, n) in enumerate(mcnk_pos): struct.pack_into('<II', out, mc + 16 * k, o, n)
    os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(out)
    print('  %s: %d chunks reshaped, %d repainted, bridges in %d MODF entries, %d -> %d bytes' % (os.path.basename(dst), nh, nt, len(newW), len(b), len(out)))
    return gone

def paint(ch, cob, dirt, grass, tc, td, tg):
    lay, al = ch.layers(); n = len(lay)
    # final weights of the layers as the client blends them (each layer over the ones below)
    Wt = [np.ones((64, 64))]
    for a in al: Wt = [w * (1 - a) for w in Wt] + [a]
    tex = [l[0] for l in lay]; eff = {l[0]: l[3] for l in lay}
    ours = (tc, td, tg) if grass.max() > 0.02 else (tc, td)
    need = [t for t in ours if t not in tex]
    while len(tex) + len(need) > 4:                                   # make room: drop the faintest layer (not the base, not ours)
        cand = [i for i in range(1, len(tex)) if tex[i] not in ours]
        i = min(cand, key=lambda i: Wt[i].sum()); Wt[0] = Wt[0] + Wt[i]; del Wt[i]; del tex[i]
    for t in need: tex.append(t); Wt.append(np.zeros((64, 64)))
    keepw = np.clip(1 - cob - dirt - grass, 0, 1); Wt = [w * keepw for w in Wt]
    Wt[tex.index(tc)] += cob; Wt[tex.index(td)] += dirt
    if tg in tex: Wt[tex.index(tg)] += grass
    S = sum(Wt); Wt = [w / np.maximum(S, 1e-6) for w in Wt]
    # back to layered alpha: alpha_k = w_k / sum_{j<=k} w_j
    acc = Wt[0].copy(); al2 = []
    for k in range(1, len(tex)):
        acc = acc + Wt[k]; al2.append(np.where(acc > 1e-6, Wt[k] / np.maximum(acc, 1e-6), 0.0))
    fl = {l[0]: l[1] for l in lay}
    lay2 = [[tex[0], fl.get(tex[0], 0), 0, eff.get(tex[0], 0)]] + [[t, fl.get(t, 0x100) | 0x100, 0, (0 if t in (tc, td) else eff.get(t, 0))] for t in tex[1:]]
    ch.set_layers(lay2, al2)
    # ground-effect map: 2 bits per 8x8 cell = the layer that wins there
    q = np.zeros(64, int)
    for cy in range(8):
        for cx in range(8):
            q[cy * 8 + cx] = int(np.argmax([w[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].sum() for w in Wt]))
    bits = bytearray(16)
    for i, v in enumerate(q): bits[i // 4] |= (v & 3) << (2 * (i % 4))
    ch.hdr[0x40:0x50] = bits

# ---------------------------------------------------------------- the manor WMO: take out the plank bridge
def strip_plank(src, dst, mat=84):
    b = bytearray(open(src, 'rb').read()); off = 0; n_ = 0
    while off + 8 <= len(b):
        tag = b[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', b, off + 4)[0]
        if tag == 'MOGP':
            p = off + 8 + 0x44; end = off + 8 + n; mopy = movi = None
            while p + 8 <= end:
                t2 = b[p:p + 4][::-1].decode('latin1'); m = struct.unpack_from('<I', b, p + 4)[0]
                if t2 == 'MOPY': mopy = (p + 8, m)
                if t2 == 'MOVI': movi = (p + 8, m)
                p += 8 + m
            M = np.frombuffer(bytes(b[mopy[0]:mopy[0] + mopy[1]]), 'u1').reshape(-1, 2)[:, 1]
            I = np.frombuffer(bytes(b[movi[0]:movi[0] + movi[1]]), '<u2').reshape(-1, 3).copy()
            sel = np.where(M == mat)[0]; I[sel] = I[sel, :1]; n_ = len(sel)
            b[movi[0]:movi[0] + movi[1]] = I.astype('<u2').tobytes()
            # the gravel walkway (material 78) keeps only its piece at the door: its gate end moves to x = -45
            p = off + 8 + 0x44; movt = None
            while p + 8 <= end:
                t2 = b[p:p + 4][::-1].decode('latin1'); m = struct.unpack_from('<I', b, p + 4)[0]
                if t2 == 'MOVT': movt = (p + 8, m)
                p += 8 + m
            V = np.frombuffer(bytes(b[movt[0]:movt[0] + movt[1]]), '<f4').reshape(-1, 3).copy()
            vi = np.unique(I[M == 78].ravel()); gate = vi[V[vi, 0] < -100]; V[gate, 0] = -45.0
            b[movt[0]:movt[0] + movt[1]] = V.astype('<f4').tobytes(); print('  gravel walkway: %d vertices moved, now x -45 .. -28 at the door' % len(gate))
        off += 8 + n
    open(dst, 'wb').write(b); print('  plank bridge: %d faces taken out of %s' % (n_, os.path.basename(dst)))

# ---------------------------------------------------------------- server height tile
def edit_map(src, dst, R):
    b = bytearray(open(src, 'rb').read())
    magic, ver, ao, asz, ho, hsz, lo_, lsz, hoo, hos = struct.unpack_from('<4s4s8I', b, 0)
    fc, fl, gh, gm = struct.unpack_from('<4sIff', b, ho); assert fl & 2 and not fl & 1
    o9 = ho + 16; o8 = o9 + 129 * 129 * 2
    V9 = np.frombuffer(bytes(b[o9:o8]), '<u2').reshape(129, 129) * (gm - gh) / 65535 + gh
    V8 = np.frombuffer(bytes(b[o8:o8 + 128 * 128 * 2]), '<u2').reshape(128, 128) * (gm - gh) / 65535 + gh
    def fix(Vg, off):
        n = Vg.shape[0]; ii, jj = np.mgrid[0:n, 0:n]; X = XTOP - (ii + off) * UNIT; Y = YTOP - (jj + off) * UNIT
        return new_height(R, X.ravel(), Y.ravel(), Vg.ravel()).reshape(n, n)
    N9 = fix(V9, 0.0); N8 = fix(V8, 0.5)
    assert N9.min() >= gh - 0.01 and N9.max() <= gm + 0.01, (N9.min(), N9.max(), gh, gm)
    q = lambda A: np.clip(np.round((A - gh) / (gm - gh) * 65535), 0, 65535).astype('<u2').tobytes()
    b[o9:o8] = q(N9); b[o8:o8 + 128 * 128 * 2] = q(N8)
    os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(b)
    print('  map %s: changed %d of %d points' % (os.path.basename(dst), int((np.abs(N9 - V9) > 0.05).sum()), N9.size))

def main(IN, OUT):
    adt = 'World/Maps/Azeroth/Azeroth_33_49.adt'; wmo = 'World/wmo/Azeroth/Buildings/Valemont/ValemontManor_000.wmo'
    ter = Terrain(open(os.path.join(IN, adt), 'rb').read()); R = route(ter)
    json.dump({k: np.asarray(v).tolist() for k, v in R.items() if k not in ('fill', 'shore')}, open(os.path.join(OUT, 'route.json'), 'w')) if os.path.isdir(OUT) else None
    gone = edit_adt(os.path.join(IN, adt), os.path.join(OUT, adt), R, ter)
    os.makedirs(os.path.dirname(os.path.join(OUT, wmo)), exist_ok=True); strip_plank(os.path.join(IN, wmo), os.path.join(OUT, wmo))
    w7 = wmo.replace('_000.wmo', '_007.wmo'); symmetric_gate(os.path.join(IN, w7), os.path.join(OUT, w7), mirror_count=2)
    edit_map(os.path.join(IN, 'server/0004933.map'), os.path.join(OUT, 'server/0004933.map'), R)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R['road'], axis=0), axis=1))]
    print('  road %.0f yd, %.1f -> %.1f high, steepest %.0f%%' % (L[-1], R['zroad'][0], R['zroad'][-1], 100 * np.abs(np.diff(R['zroad']) / np.maximum(np.diff(L), 1e-3)).max()))
    return R


# ---------------------------------------------------------------- the shore wall: symmetric either side of the gate
def wall_components(V, F):
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    n = len(V); rows = np.r_[F[:, 0], F[:, 1], F[:, 2]]; cols = np.r_[F[:, 1], F[:, 2], F[:, 0]]
    nc, lab = cg.connected_components(sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)
    return lab

def symmetric_gate(src, dst, mirror_count=4):
    """The wall's left side (local +y) gets the right side's posts mirrored across the drive (y = 0) for `mirror_count`
    posts past the gate post; left posts in between that have no mirror are taken out, and the last moved post is joined
    to the first unchanged one. Pieces move rigidly with their post; wall panels are re-laid between their new posts."""
    b = bytearray(open(src, 'rb').read()); off = 0
    while b[off:off + 4][::-1] != b'MOGP': off += 8 + struct.unpack_from('<I', b, off + 4)[0]
    end = off + 8 + struct.unpack_from('<I', b, off + 4)[0]; sub = {}; p = off + 8 + 0x44
    while p + 8 <= end:
        t2 = b[p:p + 4][::-1].decode('latin1'); m = struct.unpack_from('<I', b, p + 4)[0]; sub[t2] = (p + 8, m); p += 8 + m
    get = lambda t, dt, k: np.frombuffer(bytes(b[sub[t][0]:sub[t][0] + sub[t][1]]), dt).reshape(-1, k).copy()
    V = get('MOVT', '<f4', 3); N = get('MONR', '<f4', 3); F = get('MOVI', '<u2', 3).astype(int); M = get('MOPY', 'u1', 2)[:, 1]
    lab = wall_components(V, F); flab = lab[F[:, 0]]
    caps = []
    for c in sorted(set(flab[M == 63])):
        P = V[np.unique(F[flab == c].ravel())]; caps.append(((P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2))
    caps = np.array(caps); caps = caps[np.argsort(np.arctan2(caps[:, 1], caps[:, 0]))]
    # the two gate posts: nearest the drive's line, on each side
    gx = caps[:, 0] < -100
    right = [i for i in np.argsort(-caps[:, 1]) if gx[i] and caps[i, 1] < 0]           # walking away from the gate on -y
    left = [i for i in np.argsort(caps[:, 1]) if gx[i] and caps[i, 1] > 0]
    # follow each side by angle order from its gate post
    n = len(caps); gR = right[0]; gL = left[0]
    ang = np.arctan2(caps[:, 1], caps[:, 0])
    stepR = -1 if ang[(gR - 1) % n] < ang[gR] or True else 1
    def chain(start, direction, k):
        return [(start + direction * i) % n for i in range(k)]
    # right side runs to decreasing angle (-174 -> -165 -> ...), left side to increasing negative... use the y sign
    R_ = chain(gR, 1 if caps[(gR + 1) % n, 1] < caps[gR, 1] else -1, mirror_count + 2)
    L_ = chain(gL, 1 if caps[(gL + 1) % n, 1] > caps[gL, 1] else -1, 12)
    target = {L_[i]: np.array([caps[R_[i], 0], -caps[R_[i], 1]]) for i in range(mirror_count + 1)}
    # the first left post that is already beyond the mirrored chain's last post (further along the wall) stays and joins
    last = target[L_[mirror_count]]; keep_from = None
    sgn = np.sign(np.arctan2(caps[L_[1], 1], caps[L_[1], 0]) - np.arctan2(caps[L_[0], 1], caps[L_[0], 0]))
    for j in range(mirror_count + 1, len(L_)):
        q = caps[L_[j]]
        if sgn * (np.arctan2(q[1], q[0]) - np.arctan2(last[1], last[0])) > 0.08: keep_from = j; break
    dropped = L_[mirror_count + 1:keep_from]
    newpos = {i: caps[i].copy() for i in range(n)}; newpos.update(target)
    # chain on the left after the change: L_0..L_m (moved), then L_keep_from (unchanged)
    def owner(ci):
        P = V[np.unique(F[flab == ci].ravel())][:, :2]; cen = (P.min(0) + P.max(0)) / 2; ext = (P.max(0) - P.min(0)).max()
        dp = np.linalg.norm(caps - cen, axis=1); j = int(np.argmin(dp))
        if ext < 7.5 and dp[j] < 5.5: return ('post', j)
        best = None
        for a_, b_ in zip(L_[:-1] + R_[:-1], L_[1:] + R_[1:]):
            pa, pb = caps[a_], caps[b_]; v = pb - pa; Ls = np.linalg.norm(v); t = np.clip((cen - pa) @ v / Ls ** 2, 0, 1)
            dd = np.linalg.norm(cen - (pa + t * v))
            if dd < 6.0 and (best is None or dd < best[0]): best = (dd, a_, b_)
        if best: return ('seg', best[1], best[2])
        return ('post', j) if dp[j] < 6.5 else None
    moved = set(target) | set(dropped)
    newseg = {}
    for i in range(mirror_count): newseg[(L_[i], L_[i + 1])] = (L_[i], L_[i + 1])
    newseg[(L_[mirror_count], L_[mirror_count + 1])] = (L_[mirror_count], L_[keep_from])       # re-laid to the kept post
    killed = 0; movedc = 0; global UNOWNED; UNOWNED = []
    for ci in set(flab):
        if ci < 0: continue
        own = owner(ci)
        if own is None:
            Pq = V[np.unique(F[flab == ci].ravel())][:, :2]
            dl = min(np.linalg.norm(Pq - caps[j], axis=1).min() for j in L_[:keep_from + 1])
            if dl < 12: UNOWNED.append((ci, Pq.mean(0).round(1), Pq.min(0).round(1), Pq.max(0).round(1), sorted(set(M[flab == ci]))))
            continue
        vi = np.unique(F[flab == ci].ravel())
        if own[0] == 'post':
            j = own[1]
            if j in dropped: F[flab == ci] = F[flab == ci][:, :1]; killed += 1; continue
            if j not in target: continue
            d = newpos[j] - caps[j]
            # a mirrored post faces like its mirror: reflect its pieces across its own centre line (y), keep z
            V[vi, :2] = np.c_[V[vi, 0] - caps[j, 0] + newpos[j][0], V[vi, 1] - caps[j, 1] + newpos[j][1]]; movedc += 1
            continue
        a_, b_ = own[1], own[2]; key = (a_, b_) if (a_, b_) in newseg or (a_, b_) not in newseg else (a_, b_)
        k2 = (a_, b_) if (a_, b_) in newseg else ((b_, a_) if (b_, a_) in newseg else None)
        if a_ in dropped or b_ in dropped:
            if k2 is None or (newseg.get(k2, (None, None))[1] not in (a_, b_) and False):
                pass
        if k2 is None:
            if a_ in dropped or b_ in dropped: F[flab == ci] = F[flab == ci][:, :1]; killed += 1
            continue
        s0, s1 = k2; t0_, t1_ = newseg[k2]
        pa, pb = caps[s0], caps[s1]; qa, qb = newpos[t0_], newpos[t1_]
        v = pb - pa; Lo = np.linalg.norm(v); e = v / Lo; nrm = np.array([-e[1], e[0]])
        v2 = qb - qa; Ln = np.linalg.norm(v2); e2 = v2 / Ln; n2 = np.array([-e2[1], e2[0]])
        P = V[vi, :2] - pa; u = P @ e; w = P @ nrm
        V[vi, :2] = qa + np.outer(u * Ln / Lo, e2) + np.outer(w, n2)
        ca, sa = e2 @ e, e2 @ nrm                                                      # rotate normals by the same turn
        N2 = N[vi, :2] @ np.array([[ca, sa], [-sa, ca]]); N[vi, :2] = N2; movedc += 1
    b[sub['MOVT'][0]:sub['MOVT'][0] + sub['MOVT'][1]] = V.astype('<f4').tobytes()
    b[sub['MONR'][0]:sub['MONR'][0] + sub['MONR'][1]] = N.astype('<f4').tobytes()
    b[sub['MOVI'][0]:sub['MOVI'][0] + sub['MOVI'][1]] = F.astype('<u2').tobytes()
    # render batches: bounding boxes from their faces
    mb = sub['MOBA']
    for i in range(mb[1] // 24):
        f = struct.unpack_from('<6hIHHHBB', b, mb[0] + i * 24); s0, cnt = f[6], f[7]
        idx = F.ravel()[s0:s0 + cnt]
        if len(idx): lo = np.floor(V[idx].min(0)).astype(int); hi = np.ceil(V[idx].max(0)).astype(int); struct.pack_into('<6h', b, mb[0] + i * 24, *lo, *hi)
    open(dst, 'wb').write(b)
    print('  shore wall: left of the gate mirrored from the right (%d posts moved, %d dropped, %d pieces moved, %d taken out)' % (len(target), len(dropped), movedc, killed))
    return {int(k): v.tolist() for k, v in target.items()}, [int(x) for x in dropped], caps

if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True); main(sys.argv[1], sys.argv[2])
