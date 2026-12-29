#!/usr/bin/env python3
"""Zelda of Warcraft: the Darkmoon chest as a game model (user, 2026-12-29: likes the picture; "save the chest model since we might use it for
something else like boss keys or items when defeating the middle boss like in Zelda"). The game's TreasureChest01 with its opening, a
texture painted here and a raised moon on the lid that shines in the dark.
  build_darkmoon_chest.py <out folder> [look]   -> DarkmoonChest.m2 + .blp (for patch-Z) and .png
LOOKS holds the colours: a new look needs one line. NEVER commit what it writes (the shape is Blizzard's). Needs /tmp/wmo (m2x, m2anim)."""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, '/tmp/wmo'); import m2x, m2anim
src = open(os.path.join(H, 'valemont/textures.py')).read(); import io; exec(src[src.index('def blp('):src.index('def src_path(')])
#        name on disk: wood, metal, inside, emblem plate, emblem
LOOKS = {'DarkmoonChest': ((.27, .10, .47), (.93, .64, .24), (.36, .08, .52), (.07, .045, .15), (1., .90, .62))}
OUT, LOOK = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'DarkmoonChest'; WOOD, METAL, INSIDE, PLATE, MOON = (np.array(c) for c in LOOKS[LOOK]); os.makedirs(OUT, exist_ok=True)
DIR = 'World\\Generic\\ActiveDoodads\\Zelda\\'
M = m2anim.M2(m2x.find('TreasureChest01')); b = bytearray(M.b); u = lambda o: struct.unpack_from('<II', b, o); V = M.V; nv, ov = u(0x44)
UV = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(nv)]); view = struct.unpack_from('<11I', b, u(0x4C)[1]); I = np.frombuffer(b, '<u2', view[0], view[1]).copy(); T = np.frombuffer(b, '<u2', view[2], view[3]).copy(); F = I[T].reshape(-1, 3)
lid = M.I[:, 0] == 5
# ---- the texture: the chest on the left half, painted from where each spot sits on the closed chest
W = 512; rng = np.random.default_rng(11)
def noise(w, h, fx, fy, k=4):
    r = np.zeros((h, w))
    for i in range(k): a = rng.random((max(2, int(fy * 2 ** i)), max(2, int(fx * 2 ** i)))); r += np.asarray(Image.fromarray((a * 255).astype('u1')).resize((w, h), Image.BICUBIC), float) / 255 / 2 ** i
    return (r - r.min()) / np.ptp(r)
grain, cloud, scratch = noise(W, W, 5, 60, 4), noise(W, W, 5, 5, 5), noise(W, W, 90, 9, 3)
img = np.zeros((W, W, 3)); done = np.zeros((W, W), bool)
def paint(pos, n, is_lid, yy, xx):
    x, y, z = pos.T; ay = abs(y); ins = (n[2] < -.2) if is_lid else (n[0] * x + n[1] * y < 0) & (z > .03) & (z < .56) & (abs(x) < .53)
    ins = np.broadcast_to(ins, x.shape) & (ay < .72)
    if is_lid and n[2] < -.2: ins &= (ay < .66) & (abs(x) < .5) & (z > .60)
    g, c = grain[yy, xx], cloud[yy, xx]
    wood = WOOD * (.62 + .50 * g + .30 * (c - .5))[:, None]
    along = z if not is_lid else np.hypot(z - .55, .62 - abs(x)) * 1.0; p = along / .118; q = abs(p - np.round(p)) * .118       # planks
    wood *= (1 - .62 * np.exp(-(q / .0065) ** 2) + .20 * np.exp(-((q - .013) / .006) ** 2))[:, None]
    wood *= np.clip(.62 + .62 * z, .55, 1.12)[:, None]                                                                   # darker low down
    dist = np.min([abs(ay - .24) - .055, .775 - ay, abs(z - .61) - .055, z - .05], axis=0)                               # <0 on the metal
    wood *= (1 - .75 * np.exp(-np.clip(dist, 0, 1) / .014))[:, None]
    d = np.clip(-dist, 0, .055); met = METAL * (.60 + .34 * c + .16 * scratch[yy, xx])[:, None]
    met *= (1 - .55 * np.exp(-(d / .006) ** 2) + .55 * np.exp(-((d - .014) / .005) ** 2) - .10 * np.exp(-((d - .05) / .02) ** 2))[:, None]
    s = np.where(abs(ay - .24) < .055, z, y); r_ = np.hypot(np.where(abs(ay - .24) < .055, ay - .24, np.where(ay > .775, ay - .81, z - .61)), (s / .155 - np.round(s / .155)) * .155)   # studs
    met *= (1 + .75 * np.exp(-(r_ / .010) ** 2) - .55 * np.exp(-((r_ - .021) / .005) ** 2))[:, None]
    col = np.where((dist < 0)[:, None], met, wood)
    e = np.minimum(.72 - ay, .5 - abs(x)); vel = INSIDE * (.55 + .5 * c)[:, None] * np.clip(.45 + 2.2 * e, .3, 1.25)[:, None]
    return np.clip(np.where(ins[:, None], vel, col), 0, 1), ins
order = sorted(range(len(F)), key=lambda k: 0 if np.cross(V[F[k][1]] - V[F[k][0]], V[F[k][2]] - V[F[k][0]])[2] < 0 else 1)      # what faces up or out wins a shared spot
for k in order:
    f = F[k]; n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); n = n / (np.linalg.norm(n) + 1e-12); q = np.clip(UV[f], 0, 1) * W - .5; lo, hi = np.floor(q.min(0)).astype(int) - 1, np.ceil(q.max(0)).astype(int) + 2; lo = np.clip(lo, 0, W - 1); hi = np.clip(hi, 1, W)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); a, c, d = q; D = (c[1] - d[1]) * (a[0] - d[0]) + (d[0] - c[0]) * (a[1] - d[1])
    if abs(D) < 1e-6: continue
    l1 = ((c[1] - d[1]) * (X - d[0]) + (d[0] - c[0]) * (Y - d[1])) / D; l2 = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / D; l3 = 1 - l1 - l2; ok = (l1 >= -.012) & (l2 >= -.012) & (l3 >= -.012)
    if not ok.any(): continue
    pos = l1[ok][:, None] * V[f[0]] + l2[ok][:, None] * V[f[1]] + l3[ok][:, None] * V[f[2]]; col, _ = paint(pos, n, lid[f[0]], Y[ok], X[ok]); img[Y[ok], X[ok]] = col; done[Y[ok], X[ok]] = True
for _ in range(12):                                         # bleed over the seams
    p = np.pad(img, ((1, 1), (1, 1), (0, 0))); m = np.pad(done, 1); s = sum(p[1 + i:W + 1 + i, 1 + j:W + 1 + j] * m[1 + i:W + 1 + i, 1 + j:W + 1 + j, None] for i in (-1, 0, 1) for j in (-1, 0, 1)); w = sum(m[1 + i:W + 1 + i, 1 + j:W + 1 + j].astype(float) for i in (-1, 0, 1) for j in (-1, 0, 1)); new = ~done & (w > 0); img[new] = (s / np.maximum(w, 1)[..., None])[new]; done |= new
# right half: the emblem's plate (top) and the moon (bottom)
E = np.zeros((W, W, 3)); yy, xx = np.mgrid[0:W, 0:W]; r = np.hypot(xx - 128, yy - 128) / 128; pl = PLATE * (.7 + .9 * cloud)[..., None]; ring = np.exp(-((r - .90) / .05) ** 2)[..., None]; pl = pl * (1 - ring) + METAL * (1.0 + .35 * np.sin(np.arctan2(yy - 128, xx - 128) - 2.2))[..., None] * ring
E[:] = pl; mo = MOON * (.80 + .22 * cloud)[..., None]; E[256:, :] = mo[256:, :]
full = np.concatenate([img, E], 1); im = Image.fromarray((np.clip(full, 0, 1) * 255).astype('u1')).filter(ImageFilter.UnsharpMask(1.2, 60, 2)); im.save(os.path.join(OUT, LOOK + '.png')); open(os.path.join(OUT, LOOK + '.blp'), 'wb').write(blp(im))
# ---- the moon on the lid's front slope
up = np.array([-.24, 0, .21]); up /= np.linalg.norm(up); side = np.array([0, 1., 0]); out = np.cross(side, up); mid = np.array([.50, 0, .86]) + out * .03; R = .155
nV, nN, nU, plate, moon = [], [], [], [], []
def add(p, n, uv): nV.append(p); nN.append(n); nU.append(uv); return len(nV) - 1
at = lambda s, t, k: mid + s * side + t * up + k * out
C = 28; ring = [(1.30 * R * math.cos(a), 1.30 * R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, C, endpoint=False)]; uvp = lambda s, t: (.5 + .5 * (128 + 126 * s / (1.3 * R)) / W, (128 - 126 * t / (1.3 * R)) / W)
c0 = add(at(0, 0, .03), out, uvp(0, 0)); top = [add(at(s, t, .03), out, uvp(s, t)) for s, t in ring]; plate += [(c0, top[j], top[(j + 1) % C]) for j in range(C)]
wall = [(add(at(s, t, .03), (s * side + t * up) / (1.3 * R), uvp(s * .92, t * .92)), add(at(s, t, -.06), (s * side + t * up) / (1.3 * R), uvp(s * .85, t * .85))) for s, t in ring]
for j in range(C): a, d = wall[j]; e, f = wall[(j + 1) % C]; plate += [(a, d, e), (e, d, f)]
m = 20; o_ = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(math.radians(48), math.radians(312), m)]; cx, r_ = .42 * R, .80 * R; a0 = math.atan2(o_[0][1], o_[0][0] - cx); i_ = [(cx + r_ * math.cos(t), r_ * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, m)]
uvm = lambda s, t, dk=0: (.5 + .5 * (128 + 110 * s / R) / W, (384 - 110 * t / R) / W)
fo, fi = [add(at(s, t, .055), out, uvm(s, t)) for s, t in o_], [add(at(s, t, .055), out, uvm(s, t)) for s, t in i_]
for j in range(m - 1): moon += [(fo[j], fo[j + 1], fi[j + 1]), (fo[j], fi[j + 1], fi[j])]
for P, sgn in ((o_, 1), (i_, -1)):
    w = [(add(at(s, t, .055), out, uvm(s, t)), add(at(s, t, .025), out, uvm(s, t))) for s, t in P]
    for j in range(m - 1): a, d, e, f = *w[j], *w[j + 1]; moon += [(a, d, f), (a, f, e)] if sgn > 0 else [(a, f, d), (a, e, f)]
# the game draws the side its corners run round; make every new face turn outward like the chest's own
sgn = np.sign(np.median([np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), np.array(struct.unpack_from('<3f', b, ov + f[0] * 48 + 20))) for f in F]))
nV, nN = np.array(nV), np.array(nN)
def fix(L, ref): return [f if np.sign(np.dot(np.cross(nV[f[1]] - nV[f[0]], nV[f[2]] - nV[f[0]]), ref(f))) == sgn else (f[0], f[2], f[1]) for f in L]
plate = fix(plate, lambda f: nN[f[0]])
def mref(f):                                                # a moon's wall looks away from the moon's own flesh
    if np.ptp((nV[list(f)] - mid) @ out) < 1e-6: return out
    c = nV[list(f)].mean(0) - mid; s, t = c @ side, c @ up; return (s * side + t * up) if math.hypot(s, t) > .97 * R * math.cos(math.pi * 264 / 360 / (m - 1)) - 1e-6 and abs(math.hypot(s, t) - R) < abs(math.hypot(s - cx, t) - r_) else -((s - cx) * side + t * up)
moon = fix(moon, mref)
# ---- the model file: everything new goes to the end, the header points there
def put(data):
    while len(b) % 16: b.append(0)
    o = len(b); b.extend(data); return o
N = nv + len(nV); verts = bytearray(b[ov:ov + nv * 48])
for k in range(nv): struct.pack_into('<2f', verts, k * 48 + 32, UV[k][0] * .5, UV[k][1])
for p, n, q in zip(nV, nN, nU): verts += struct.pack('<3f4B4B3f4f', *p, 255, 0, 0, 0, 5, 0, 0, 0, *n, *q, 0, 0)
struct.pack_into('<II', b, 0x44, N, put(verts)); plate, moon = np.array(plate).ravel() + nv, np.array(moon).ravel() + nv; nt = len(T); idx = np.concatenate([I, np.arange(nv, N)]).astype('<u2'); assert (I == np.arange(nv)).all(); tris = np.concatenate([T, plate, moon]).astype('<u2'); np1 = c0 + nv
nplate = min(moon) - nv
props = bytes(b[view[5]:view[5] + nv * 4]); lp = props[4 * int(np.where(lid)[0][0]):][:4]; props += lp * len(nV)
rf = struct.pack('<4H', *struct.unpack_from('<2H', b, u(0x84)[1]), 1, 0); struct.pack_into('<II', b, 0x84, 2, put(rf))
nview, oview = u(0x4C); oi, ot, op = put(idx.tobytes()), put(tris.tobytes()), put(props)
for k in range(nview):
    v = list(struct.unpack_from('<11I', b, oview + k * 44)); s0 = bytearray(b[v[7]:v[7] + 32]); combo = struct.unpack_from('<H', s0, 14)[0]; struct.pack_into('<HHHH', s0, 4, 0, nv + nplate, 0, nt + len(plate))
    s1 = bytearray(s0); struct.pack_into('<HHHH', s1, 4, nv + nplate, len(nV) - nplate, nt + len(plate), len(moon)); struct.pack_into('<3f', s1, 20, *mid)
    t0 = b[v[9]:v[9] + 24]; t1 = bytearray(t0); struct.pack_into('<HH', t1, 4, 1, 1); struct.pack_into('<H', t1, 10, 1)
    struct.pack_into('<11I', b, oview + k * 44, len(idx), oi, len(tris), ot, len(idx), op, 2, put(bytes(s0) + bytes(s1)), 2, put(bytes(t0) + bytes(t1)), v[10])
name = (DIR + LOOK + '.blp').encode() + b'\0'; struct.pack_into('<II', b, u(0x5C)[1] + 8, len(name), put(name)); struct.pack_into('<II', b, 8, len(LOOK) + 1, put(LOOK.encode() + b'\0'))
open(os.path.join(OUT, LOOK + '.m2'), 'wb').write(b); print(LOOK, len(b), 'bytes,', N, 'corners,', len(tris) // 3, 'faces,', 'turn', sgn)
