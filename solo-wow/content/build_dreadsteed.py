#!/usr/bin/env python3
"""Zelda of Warcraft: the Darkmoon dreadsteed, the prize of the card championship (user, 2026-12-27: "I was thinking like the warlock epic mount with the darkmoon colors also the
steps trails"; the look of tools/mount_render/render_dreadsteed.py approved: "It's so beautiful").
The game's felsteed (Nightmare.m2) with its bones and movements. New here: a finer body whose blanket, plates and saddle stand out, a painted skin, horns, spikes, three glowing moons,
a mane and tail of fire (sheets whose picture flows, and particles), and a glowing moon left on the ground by every step of a walk or a run.
  build_dreadsteed.py <out folder>   -> DarkmoonSteed.m2, DarkmoonSteedSkin/Mane/Fire/Moon/Glow .blp + .png   (for Creature\\DarkmoonSteed\\ in patch-Z)
NEVER commit what it writes (the body is Blizzard's). Needs /tmp/wmo (m2x, m2anim) and the client's model.MPQ."""
import io, math, os, struct, sys
import numpy as np, cv2
from PIL import Image, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, '/tmp/wmo'); import m2x, m2anim
s_ = open(os.path.join(H, 'valemont/textures.py')).read(); exec(s_[s_.index('def blp('):s_.index('def src_path(')])
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); DIR = 'Creature\\DarkmoonSteed\\'; N = 'DarkmoonSteed'; rng = np.random.default_rng(7)
M = m2anim.M2(m2x.find('Nightmare')); b = bytearray(M.b); u = lambda o: struct.unpack_from('<II', b, o); nv0, ov = u(0x44); R = np.array(M.V, float)
UV0 = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(nv0)]); view = struct.unpack_from('<11I', b, u(0x4C)[1]); I0 = np.frombuffer(bytes(b), '<u2', view[0], view[1]); F0 = I0[np.frombuffer(bytes(b), '<u2', view[2], view[3])].reshape(-1, 3)
# ---- the old mane and tail out
c = R[F0].mean(1); tail = np.where(c[:, 2] > 1.0, c[:, 0] < -.82, c[:, 0] < -.97)
mane = (c[:, 0] < 1.66) & (c[:, 0] > .5) & (c[:, 2] > np.interp(c[:, 0], [.55, .78, 1.13, 1.55], [2.0, 2.10, 2.37, 2.43]) + .004) & (np.abs(c[:, 1]) < .1)
flat = (np.abs(R[F0][:, :, 1]).max(1) < .05) & (R[F0][:, :, 2].min(1) > 1.6) & (c[:, 0] < 1.75); lone = (np.ptp(R[F0][:, :, 1], axis=1) < .001) & (c[:, 0] < -.8)       # thin sheets of hair left over
F = F0[~(tail | mane | flat | lone)]; tailv = np.unique(F0[tail]); _, weld = np.unique(R.round(3), axis=0, return_inverse=True); weld = weld.ravel()
def normals(V, F, w):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); s = np.zeros((w.max() + 1, 3))
    for k in range(3): np.add.at(s, w[F[:, k]], n)
    return (s / (np.linalg.norm(s, axis=1)[:, None] + 1e-9))[w]
NR = normals(R, F, weld); file_n = np.array([struct.unpack_from('<3f', b, ov + k * 48 + 20) for k in range(nv0)]); turned = np.sign(np.median((NR * file_n).sum(1))); NR *= turned
W0 = np.zeros((nv0, len(M.bones)))
for k in range(4): W0[np.arange(nv0), M.I[:, k]] += M.W[:, k]
# ---- the paint: the same lines the approved picture was made with, for any point of the body at rest
p_ = open(os.path.join(H, '../tools/mount_render/render_dreadsteed.py')).read(); p_ = p_[p_.index("x, y, z = r.T; ay"):p_.index("p += npz * dis[:, None]")]; k_ = ".42 - np.hypot((x - .93) * .95, z - 1.50)"; assert k_ in p_
PAINT = compile(p_.replace(k_, ".42 - np.hypot((x - .93) * np.where(x > .93, .58, .95), z - 1.50)"), 'paint', 'exec')      # the shoulder plate goes right round the chest
def paint(pos, nr):
    g = dict(r=pos, nr=nr, math=math, np=np); exec(PAINT, g); return g['col'], g['met'], g['rou'], g['dis']
# ---- a finer body: every face in sixteen, then the armour pushed out
A = np.concatenate([R, NR, UV0, W0], 1); T = F
for _ in range(2):
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); q, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel(); n = len(T); mid = len(A) + inv
    A = np.concatenate([A, (A[q[:, 0]] + A[q[:, 1]]) / 2]); a_, b_, d_ = mid[:n], mid[n:2 * n], mid[2 * n:]
    T = np.concatenate([np.stack(k, 1) for k in ((T[:, 0], a_, d_), (a_, T[:, 1], b_), (d_, b_, T[:, 2]), (a_, b_, d_))])
pos, nr = A[:, :3].copy(), A[:, 3:6] / (np.linalg.norm(A[:, 3:6], axis=1)[:, None] + 1e-9); dis = paint(pos, nr)[3]; BP = pos + nr * dis[:, None]; _, w2 = np.unique(pos.round(4), axis=0, return_inverse=True); BN = normals(BP, T, w2.ravel()) * turned; BN = BN * .6 + nr * .4; BN /= np.linalg.norm(BN, axis=1)[:, None]
V, Nn, U, Wt = [*BP], [*BN], [*A[:, 6:8]], [*A[:, 8:]]; parts = {'body': T.tolist(), 'glow': [], 'fire': []}; body_n = len(V)
near = lambda q, pool=slice(None): np.argmin(((A[pool, :3] - np.asarray(q)) ** 2).sum(1))
def only(k): w = np.zeros(len(M.bones)); w[k] = 1; return w
def add(P, Fc, uv, wt, part, flip=False):
    k0 = len(V); P = np.asarray(P, float); Fc = [(f[0], f[2], f[1]) if flip else f for q in Fc for f in ([q] if len(q) == 3 else [(q[0], q[1], q[2]), (q[0], q[2], q[3])])]; n = np.zeros_like(P)
    for f in Fc:
        m = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
        for i in f: n[i] += m
    n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9) * turned; V.extend(P); Nn.extend(n); U.extend(uv if np.ndim(uv) == 2 else [uv] * len(P)); Wt.extend(wt if np.ndim(wt) == 2 else [wt] * len(P)); parts[part] += [[i + k0 for i in f] for f in Fc]
def tube(path, rad, n=8):
    path = np.asarray(path, float); P, Fc = [], []; a = None
    for i, (q, rr) in enumerate(zip(path, rad)):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9; a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)) if a is None else a - d * (a @ d); a /= np.linalg.norm(a); c_ = np.cross(d, a)
        P += [q + rr * (math.cos(t) * a + math.sin(t) * c_) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(len(path) - 1): Fc += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    return P, Fc
def crescent(R0, th, n=22, cut=50):
    o = [(R0 * math.cos(t), R0 * math.sin(t)) for t in np.linspace(math.radians(cut), math.radians(360 - cut), n)]; c_ = R0 * .42; r2 = R0 * .80; a0 = math.atan2(o[0][1], o[0][0] - c_)
    i = [(c_ + r2 * math.cos(t), r2 * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, n)]; i[0], i[-1] = o[0], o[-1]; P = [(s, h, v) for h in (-th, th) for s, v in o + i]; m = 2 * n
    return np.array(P), [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(m + k + 1, m + k, m + n + k, m + n + k + 1) for k in range(n - 1)] + [(k + 1, k, m + k, m + k + 1) for k in range(n - 1)] + [(n + k, n + k + 1, m + n + k + 1, m + n + k) for k in range(n - 1)]
# ---- the skin
S = 1024; img = np.zeros((S, S, 3)); done = np.zeros((S, S), bool)
def noise(w, h, fx, fy, k=4):
    r_ = np.zeros((h, w))
    for i in range(k): a = rng.random((max(2, int(fy * 2 ** i)), max(2, int(fx * 2 ** i)))).astype('f'); r_ += cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC) / 2 ** i
    return (r_ - r_.min()) / np.ptp(r_)
big = np.linalg.norm(np.cross(R[F[:, 1]] - R[F[:, 0]], R[F[:, 2]] - R[F[:, 0]]), axis=1)
for f in F[np.argsort(-big)]:                               # some pieces share a place on the skin: the bigger one wins
    q = UV0[f] * S - .5; lo = np.clip(np.floor(q.min(0)).astype(int) - 2, 0, S - 1); hi = np.clip(np.ceil(q.max(0)).astype(int) + 3, 1, S); X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); a, e, d = q; D = (e[1] - d[1]) * (a[0] - d[0]) + (d[0] - e[0]) * (a[1] - d[1])
    if abs(D) < 1e-6: continue
    l1 = ((e[1] - d[1]) * (X - d[0]) + (d[0] - e[0]) * (Y - d[1])) / D; l2 = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / D; l3 = 1 - l1 - l2; ok = (np.minimum(np.minimum(l1, l2), l3) >= -.03) & ~done[lo[1]:hi[1], lo[0]:hi[0]]
    if not ok.any(): continue
    L = np.stack([l1[ok], l2[ok], l3[ok]], 1); P = L @ R[f]; nn = L @ NR[f]; nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; co, me, ro, di = paint(P, nn)
    n3 = np.sin(P[:, 0] * 41 + np.sin(P[:, 2] * 23) * 2) * np.sin(P[:, 2] * 37 + P[:, 1] * 19); up = np.clip(nn[:, 2], -1, 1); gold = (me > .9) & (co[:, 0] > .5); plate = (me > .5) & ~gold; cloth = (me == 0) & (di > 0)
    # light and wear painted in, as the game's own skins have it
    k = np.where(gold, .80 + .42 * up + .14 * n3, np.where(plate, 1.25 + 1.1 * np.clip(up, 0, 1) + .22 * n3 + .9 * np.exp(-((up - .35) / .12) ** 2), np.where(cloth, 1.00 + .40 * up + .08 * np.sin(P[:, 0] * 260) * np.sin(P[:, 2] * 260), 1.02 + .80 * up + .18 * n3)))
    co = co * k[:, None]; co += np.where(gold, .18 * np.exp(-((up - .45) / .16) ** 2), 0)[:, None] * np.array([1, .9, .6]); yy, xx = Y[ok], X[ok]; img[yy, xx] = co; done[yy, xx] = True
use = done.copy()
for _ in range(10):
    p = np.pad(img, ((1, 1), (1, 1), (0, 0))); m = np.pad(done, 1); sm = sum(p[1 + i:S + 1 + i, 1 + j:S + 1 + j] * m[1 + i:S + 1 + i, 1 + j:S + 1 + j, None] for i in (-1, 0, 1) for j in (-1, 0, 1)); w = sum(m[1 + i:S + 1 + i, 1 + j:S + 1 + j].astype(float) for i in (-1, 0, 1) for j in (-1, 0, 1)); new = ~done & (w > 0); img[new] = sm[new] / w[new][:, None]; done |= new
# the eyes of fire, and two free spots for plain gold and for the moons
fr_ = (~use).astype('u1'); fr_[[0, -1]] = 0; fr_[:, [0, -1]] = 0; dist = cv2.distanceTransform(fr_, cv2.DIST_L2, 5); spot = []
for k in range(2): j = np.unravel_index(np.argmax(dist), dist.shape); rr = min(46, int(dist[j] * .68)); spot.append((j, rr)); dist[max(0, j[0] - 2 * rr):j[0] + 2 * rr, max(0, j[1] - 2 * rr):j[1] + 2 * rr] = 0
print('free spots', spot); gy, gx = np.mgrid[0:S, 0:S]
for (j, rr), co in zip(spot, ((.96, .66, .20), (1., .86, .50))): q = (abs(gy - j[0]) < rr) & (abs(gx - j[1]) < rr); img[q] = np.array(co) * (.80 + .35 * (1 - (gy[q] - j[0] + rr) / (2 * rr)))[:, None]
GOLDUV, MOONUV = [((j[1] + .5) / S, (j[0] + .5) / S) for j, _ in spot]; goldspan = spot[0][1] * .7 / S
skin = Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.42) * 255).astype('u1')).filter(ImageFilter.UnsharpMask(1.4, 70, 2))
def shade(P, n):                                            # plain gold, lighter where it looks up
    return [(GOLDUV[0], GOLDUV[1] - goldspan * q[2]) for q in n]
# ---- horns, spikes, moons
up_ = lambda P: np.array(P) - np.mean(P, 0)
def goldpart(P, Fc, wt):
    d = up_(P); d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9); add(P, Fc, np.array(shade(P, d)), wt, 'body', GF)
GF = False; tp, tf = tube([(0, 0, 0), (0, 0, 1)], [.1, .1]); tp = np.array(tp); f = tf[0]; GF = np.sign(np.cross(tp[f[1]] - tp[f[0]], tp[f[2]] - tp[f[0]]) @ (tp[f[0]] * (1, 1, 0))) != turned          # the game draws the side its corners run round
for sd in (-1, 1): pts = [(1.66 - .10 * t - .34 * t * t, sd * (.10 + .20 * math.sin(t * 2.2)), 2.36 + .42 * t + .06 * t * t) for t in np.linspace(0, 1, 12)]; goldpart(*tube(pts, np.linspace(.050, .004, 12), 10), only(43))
for spots, tilt, h in (([(.80, 2.02), (.93, 2.13), (1.06, 2.24), (1.20, 2.31), (1.34, 2.35)], (-.05, 0, 0), .17), ([(-.42, 2.05), (-.58, 2.05), (-.70, 2.05)], (-.06, 0, 0), .15)):
    for sx, sz in spots: j = near((sx, 0, sz)); n0 = nr[j]; goldpart(*tube([BP[j] - n0 * .03, BP[j] + n0 * .06, BP[j] + n0 * h + tilt], [.036, .026, .002], 7), A[j, 8:])
P, Fc = crescent(.15, .018); ca, sa = math.cos(-1.05), math.sin(-1.05); add([(1.74 + v[0] * ca + v[2] * sa, v[1], 2.56 - v[0] * sa + v[2] * ca) for v in P], Fc, MOONUV, only(43), 'glow'); MOONS = [(43, (1.72, 0, 2.60), .34)]
for sd in (-1, 1):
    j = near((.95, sd * .42, 1.52)); n0 = nr[j]; up = np.array([0, 0, 1.]) - n0 * n0[2]; up /= np.linalg.norm(up); fr = np.cross(up, n0); fr = fr if fr[0] > 0 else -fr; P, Fc = crescent(.17, .014); base = BP[j]
    add([base + n0 * (.035 + v[1]) + fr * v[0] + up * v[2] for v in P], Fc, MOONUV, A[j, 8:], 'glow'); MOONS.append((int(np.argmax(A[j, 8:])), tuple(base + n0 * .05), .36))
# ---- fire in sheets: the mane stands along the neck, the tail hangs from the croup. u runs along (it flows), v from the root (1) to the tips (0)
crest = np.array([(1.66, 2.46), (1.54, 2.47), (1.42, 2.44), (1.28, 2.40), (1.14, 2.35), (1.00, 2.26), (.88, 2.16), (.76, 2.07), (.64, 2.00)])
for lean, hgt, off in ((0, .46, 0), (.30, .40, .33), (-.30, .40, .66)):
    P, uv, wt = [], [], []
    for k, (sx, sz) in enumerate(crest):
        j = near((sx, 0, sz)); t = k / (len(crest) - 1); hh = hgt * (.55 + .9 * math.sin(math.pi * min(1, t * .9 + .12))) * (1 - .30 * t ** 3)
        for v in (0, .5, 1): P.append((sx - .55 * hh * v ** 1.3, lean * hh * v, sz - .05 + hh * v * (1 - .15 * v))); uv.append((t * 1.6 + off - .25 * v, 1 - v)); wt.append(A[j, 8:])
    n = len(crest); add(P, [(k * 3 + i, (k + 1) * 3 + i, (k + 1) * 3 + i + 1, k * 3 + i + 1) for k in range(n - 1) for i in (0, 1)], np.array(uv), np.array(wt), 'fire')
kn = np.array([(-.80, 1.86), (-.93, 1.74), (-1.00, 1.55), (-1.06, 1.30), (-1.11, 1.02), (-1.15, .75), (-1.24, .48), (-1.42, .22)])
def tailw(q):                                               # like the old tail's own corners near there
    d = ((R[tailv] - (q[0], 0, q[1])) ** 2).sum(1) ** .5; k = np.argsort(d)[:6]; w = 1 / (d[k] + .03); return (W0[tailv[k]] * w[:, None]).sum(0) / w.sum()
for ang, off in ((0, 0), (math.pi / 3, .33), (-math.pi / 3, .66)):
    P, uv, wt = [], [], []
    for k, (sx, sz) in enumerate(kn):
        t = k / (len(kn) - 1); wd = .10 + .17 * math.sin(math.pi * min(1, .18 + t * .9)) ; d = kn[min(k + 1, len(kn) - 1)] - kn[max(k - 1, 0)]; d = np.array([d[0], 0, d[1]]) / np.linalg.norm(d); side = np.cross(d, (0, 1, 0)); w_ = tailw((sx, sz))
        for v in (-1, 0, 1): P.append(np.array([sx, 0, sz]) + (math.cos(ang) * side + math.sin(ang) * np.array([0, 1., 0])) * wd * v * 1.2); uv.append((t * 2.0 + off, .5 * (1 - abs(v)) + .44 if v == 0 else .02)); wt.append(w_)
    n = len(kn); add(P, [(k * 3 + i, (k + 1) * 3 + i, (k + 1) * 3 + i + 1, k * 3 + i + 1) for k in range(n - 1) for i in (0, 1)], np.array(uv), np.array(wt), 'fire')
# ---- pictures of fire, moon and glow
CK = [0, .22, .55, 1]; CC = np.array([[1., .66, .20], [1., .28, .30], [.72, .10, .66], [.26, .07, .86]]); ramp = lambda t: np.stack([np.interp(t, CK, CC[:, k]) for k in range(3)], -1)
w, h = 512, 128; yy, xx = np.mgrid[0:h, 0:w]; hv = 1 - (yy + .5) / h; th = 2 * math.pi * xx / w; warp = np.zeros((h, w)); edge = np.zeros((h, w))
for k, am in ((3, .5), (5, .35), (8, .28), (13, .2), (21, .12)): ph = rng.uniform(0, 6.28); warp += am * np.sin(k * th + ph + hv * k * .55); edge += am * np.sin(k * 2 * th + ph * 2 + hv * 2.2 * k * .5)
tip = .66 + .22 * warp / 1.0; body_ = np.clip((tip - hv) * 4.5, 0, 1); streak = .72 + .28 * np.clip(edge, -1, 1); al = np.clip(body_ * streak * np.clip(1.15 - hv * .75, 0, 1), 0, 1); al *= np.clip((hv + .02) * 30, 0, 1) * np.clip((1 - hv) * 9, 0, 1)
co = ramp(np.clip(hv * 1.15 + .10 * (1 - body_), 0, 1)); co = co + np.clip(.45 - hv, 0, 1)[..., None] * np.array([.35, .55, .45]) * body_[..., None]; mane_im = Image.fromarray((np.clip(np.concatenate([co, al[..., None]], -1), 0, 1) * 255).astype('u1'), 'RGBA')
fire = np.zeros((256, 256))
for k in range(16):                                         # sixteen licks, each older than the one before
    t = k / 15; n = 64; yy, xx = np.mgrid[0:n, 0:n] / (n - 1.); no = cv2.resize(rng.random((6, 6)).astype('f'), (n, n), interpolation=cv2.INTER_CUBIC) - .5; X = xx + no * (.18 + .3 * t) * (1 - yy); wd = (.34 * np.clip(yy, 0, 1) ** 1.1 * np.clip((1 - yy) * 2.6, 0, 1) ** .6) * (1 - .2 * t) + .012
    q = np.clip(1 - ((X - .5) / wd) ** 2, 0, 1) ** 1.6 * np.clip(yy * 3.5, 0, 1) * np.clip((1 - yy) * 7, 0, 1); q *= 1 - t * np.clip(cv2.resize(rng.random((9, 9)).astype('f'), (n, n), interpolation=cv2.INTER_CUBIC) * 1.5 - .2, 0, 1); fire[k // 4 * 64:k // 4 * 64 + 64, k % 4 * 64:k % 4 * 64 + 64] = q
white = lambda a: Image.fromarray((np.clip(np.concatenate([np.ones(a.shape + (3,)), a[..., None]], -1), 0, 1) * 255).astype('u1'), 'RGBA'); fire_im = white(fire)
n = 128; yy, xx = np.mgrid[0:n, 0:n] / (n - 1.) * 2 - 1; R0 = .74; m = ((np.hypot(xx, yy) < R0) & (np.hypot(xx - R0 * .42, yy) > R0 * .80)).astype('f'); m4 = cv2.GaussianBlur(m, (0, 0), 1.0); moon_im = white(np.clip(m4 + .55 * cv2.GaussianBlur(m, (0, 0), 7), 0, 1)); glow_im = white(np.clip(1 - np.hypot(*(np.mgrid[0:64, 0:64] / 31.5 - 1)), 0, 1) ** 2.2)
for nm, im in (('Skin', skin), ('Mane', mane_im), ('Fire', fire_im), ('Moon', moon_im), ('Glow', glow_im)): im.save(f'{OUT}/{N}{nm}.png'); open(f'{OUT}/{N}{nm}.blp', 'wb').write(blp(im, nm != 'Skin'))
# ---- the file: everything new at the end, the header points there
def put(d):
    while len(b) % 16: b.append(0)
    o = len(b); b.extend(d); return o
order = parts['body'] + parts['glow'] + parts['fire']; remap = {}; idv = []
for f in order:
    for i in f:
        if i not in remap: remap[i] = len(idv); idv.append(i)
tri = np.array([[remap[i] for i in f] for f in order], '<u2').ravel(); nv = len(idv); assert nv < 65536; verts = bytearray(); prop = bytearray()
for i in idv:
    w_ = np.asarray(Wt[i]); k = np.argsort(-w_)[:4]; q = w_[k] / w_[k].sum(); q = np.round(q * 255).astype(int); q[0] += 255 - q.sum(); k = np.where(q > 0, k, 0); verts += struct.pack('<3f4B4B3f4f', *V[i], *q.tolist(), *k.tolist(), *Nn[i], *U[i], 0, 0); prop += bytes(k.tolist())
struct.pack_into('<II', b, 0x44, nv, put(verts)); ids, tr, pr = put(np.arange(nv, dtype='<u2').tobytes()), put(tri.tobytes()), put(prop); nview, oview = u(0x4C); s0 = bytearray(b[view[7]:view[7] + 32]); subs = bytearray(); units = bytearray(); v0 = t0 = 0
for k, nm in enumerate(('body', 'glow', 'fire')):
    fs = parts[nm]; cnt = len({i for f in fs for i in f}); q = bytearray(s0); struct.pack_into('<8H', q, 0, k, 0, v0, cnt, t0, len(fs) * 3, struct.unpack_from('<H', s0, 12)[0], 0); mid = np.mean([V[i] for f in fs for i in f], 0); struct.pack_into('<3f', q, 20, *mid); subs += q
    units += struct.pack('<12H', 0 if nm == 'fire' else 16, 0, k, k, 0xFFFF, k, 0, 1, [0, 0, 1][k], 0, 0, [0, 0, 1][k]); v0 += cnt; t0 += len(fs) * 3
assert v0 == nv
so, uo = put(subs), put(units)
for k in range(nview): struct.pack_into('<11I', b, oview + k * 44, nv, ids, len(tri), tr, nv, pr, 3, so, 3, uo, 256)
struct.pack_into('<II', b, 0x84, 3, put(struct.pack('<6H', 0, 0, 1, 0, 1 | 4 | 16, 2)))                             # the body takes the light; the moons and the fire shine by themselves
T_ = ['Skin', 'Mane', 'Fire', 'Moon', 'Glow']; rec = b''.join(struct.pack('<4I', 0, 3 if t == 'Mane' else 0, len(DIR + N + t) + 5, put((DIR + N + t + '.blp').encode() + b'\0')) for t in T_); struct.pack_into('<II', b, 0x5C, 5, put(rec)); struct.pack_into('<II', b, 0x94, 2, put(struct.pack('<2H', 0, 1)))
def track(keys, fmt='<f', interp=0, gseq=-1, ranges=None):   # keys: (time, value...)
    rg = ranges or [(0, len(keys) - 1)]
    return struct.pack('<hhIIIIII', interp, gseq, len(rg), put(b''.join(struct.pack('<2I', *q) for q in rg)), len(keys), put(b''.join(struct.pack('<I', k[0]) for k in keys)), len(keys), put(b''.join(struct.pack(fmt, *k[1:]) for k in keys)))
gs = [struct.unpack_from('<I', b, u(0x14)[1] + 4 * k)[0] for k in range(u(0x14)[0])] + [1900]; struct.pack_into('<II', b, 0x14, len(gs), put(struct.pack('<%dI' % len(gs), *gs)))
empty = struct.pack('<hhIIIIII', 0, -1, 0, 0, 0, 0, 0, 0); struct.pack_into('<II', b, 0x74, 1, put(track([(0, 0, 0, 0), (1900, -1, 0, 0)], '<3f', 1, len(gs) - 1) + empty + empty)); struct.pack_into('<II', b, 0xAC, 2, put(struct.pack('<2h', -1, 0)))
# ---- the particles: the felsteed's own eight in the new colours, more along the mane and tail, a glow on the moons, and a moon on the ground at every step
ne, oe = u(0x13C); E = [bytearray(b[oe + k * 0x1F8:oe + (k + 1) * 0x1F8]) for k in range(ne)]; argb = lambda c_, a: int(a * 255) << 24 | int(c_[0] * 255) << 16 | int(c_[1] * 255) << 8 | int(c_[2] * 255)
GOLD, PINK, VIO = (1., .70, .24), (1., .25, .48), (.42, .10, .95)
def emitter(base, **k):
    e = bytearray(E[base])
    for nm, v in k.items():
        if nm in TR: e[TR[nm]:TR[nm] + 28] = v if isinstance(v, bytes) else track([(0, v)])
        elif nm == 'flags': struct.pack_into('<I', e, 4, v)
        elif nm == 'pos': struct.pack_into('<3f', e, 8, *v)
        elif nm == 'bone': struct.pack_into('<H', e, 0x14, v)
        elif nm == 'tex': struct.pack_into('<H', e, 0x16, v)
        elif nm == 'tiles': struct.pack_into('<2H', e, 0x30, *v)
        elif nm == 'mid': struct.pack_into('<f', e, 0x14C, v)
        elif nm == 'col': struct.pack_into('<3I', e, 0x150, *v)
        elif nm == 'size': struct.pack_into('<3f', e, 0x15C, *v)
        elif nm == 'cells': struct.pack_into('<10H', e, 0x168, *v, 0, 0, 0, 0)
        elif nm == 'twinkle': struct.pack_into('<4f', e, 0x180, *v)
        elif nm == 'gate': e[0x1DC:0x1F8] = v
        else: raise KeyError(nm)
    return e
TR = dict(speed=0x34, var=0x50, lat=0x6C, lon=0x88, grav=0xA4, life=0xC0, rate=0xDC, len=0xF8, wid=0x114)
LICK, ONE = (0, 7, 1, 8, 15, 1), (0, 0, 1, 0, 0, 1); warm = [argb(GOLD, .80), argb(PINK, .62), argb(VIO, 0)]; L = []
for k in range(8):
    if k in (0, 1, 6, 7): L.append(emitter(k, tex=2, cells=LICK, col=warm, size=(.13, .28, .12), life=.65, speed=.75, rate=46., mid=.45))           # the hooves
    elif k in (3, 4): L.append(emitter(k, flags=0x4011, tex=2, cells=LICK, col=[argb((1, .86, .45), .9), argb(PINK, .5), argb(VIO, 0)], size=(.035, .075, .02)))       # the eyes
    else: L.append(emitter(k, tex=2, cells=LICK, col=[argb(PINK, .35), argb(VIO, .45), argb(VIO, 0)], size=(.03, .09, .03)))                             # the breath
for sx, sz, g in ((1.56, 2.50, .30), (1.36, 2.46, .34), (1.16, 2.38, .36), (.96, 2.24, .32), (.80, 2.12, .22)): j = near((sx, 0, sz)); L.append(emitter(0, bone=int(np.argmax(A[j, 8:])), pos=(sx - .05, 0, sz + .06), tex=2, cells=LICK, col=[argb(GOLD, .55), argb(PINK, .48), argb(VIO, 0)], size=(.16, g, .14), life=.8, speed=.85, rate=34., len=.22, wid=.10, mid=.4))
for k in (1, 2, 4, 5, 6): q = kn[k]; w_ = tailw(q); L.append(emitter(0, bone=int(np.argmax(w_)), pos=(q[0], 0, q[1]), tex=2, cells=LICK, col=[argb(GOLD, .55), argb(PINK, .48), argb(VIO, 0)], size=(.15, .27, .10), life=.7, speed=.35, rate=34., len=.16, wid=.12, mid=.4))
for bone, q, sz in MOONS: L.append(emitter(2, flags=0x11, bone=bone, pos=q, tex=4, tiles=(1, 1), cells=ONE, col=[argb((1, .72, .35), .0), argb((1, .70, .38), .34), argb((1, .6, .5), .0)], size=(sz, sz, sz), life=1.2, speed=0., var=0., rate=8., len=.01, wid=.01, mid=.5, twinkle=(1, 1, 1, 1)))
# when does each hoof stand on the ground? read from the walk and the run
HOOF = ((65, (.87, .21, .06)), (66, (.87, -.21, .06)), (69, (-.70, .21, .06)), (70, (-.70, -.21, .06))); ai = {a[0]: i for i, a in reversed(list(enumerate(M.anims)))}
def where(anim, t, bone, q):
    i = ai[anim]; tm = M.anims[i][2] + (M.anims[i][3] - M.anims[i][2]) * t; m = np.eye(4); ch = []; k = bone
    while k >= 0: ch.append(k); k = M.bones[k][0]
    for k in reversed(ch):
        par, tr_, piv = M.bones[k]; t3 = M.val(tr_[0], i, tm, 12, '<3f', np.zeros(3)); r3 = m2anim.qmat(M.val(tr_[1], i, tm, 16, '<4f', np.array([0, 0, 0, 1.]))) * M.val(tr_[2], i, tm, 12, '<3f', np.ones(3)); x = np.eye(4); x[:3, :3] = r3; x[:3, 3] = piv + t3 - r3 @ piv; m = m @ x
    return (m @ np.append(q, 1))[:3]
for bone, q in HOOF:
    keys, rg, at_ = [], [], None
    for i, a in enumerate(M.anims):
        k0 = len(keys); keys.append((a[2], 0))
        if a[0] in (4, 5) and ai[a[0]] == i:
            ts = np.linspace(0, 1, 61)[:-1]; z = np.array([where(a[0], t, bone, q)[2] for t in ts]); low = z < z.min() + .035; first = [k for k in range(60) if low[k] and not low[k - 1]] or [int(np.argmin(z))]; k = (first[0] + 2) % 60; t = a[2] + (a[3] - a[2]) * ts[k]; spotx = where(a[0], ts[k], bone, q); print('hoof', bone, 'clip', a[0], 'down at %.2f' % ts[k], 'steps', len(first), 'at', spotx.round(2), 'lowest', z.min().round(3))
            if a[0] == 5: at_ = spotx
            on = sorted(a[2] + (t - a[2] + h_ * (a[3] - a[2])) % (a[3] - a[2] - 80) for h_ in ((0, .5) if a[0] == 5 else (0,)))       # at a run two moons for each hoof, or the trail is thin
            for t in on: keys += [(int(t), 1), (int(t) + 70, 0)]
        rg.append((k0, len(keys) - 1))
    L.append(emitter(0, flags=0x1 | 0x1000 | 0x8000, bone=2, pos=(at_[0], at_[1], .05), tex=3, tiles=(1, 1), cells=ONE, col=[argb(GOLD, .95), argb(PINK, .70), argb(VIO, 0)], size=(.27, .27, .25), life=4.5, speed=0., var=0., rate=3.2, len=0., wid=0., mid=.28, twinkle=(1, 1, 1, 1), gate=track(keys, '<B', 0, -1, rg)))
struct.pack_into('<II', b, 0x13C, len(L), put(b''.join(bytes(e) for e in L))); struct.pack_into('<II', b, 8, len(N) + 1, put(N.encode() + b'\0'))
open(f'{OUT}/{N}.m2', 'wb').write(b); print(N, len(b), 'bytes,', nv, 'corners,', len(tri) // 3, 'faces:', {k: len(v) for k, v in parts.items()}, len(L), 'emitters')
