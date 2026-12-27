"""Concept: the championship mount as a Darkmoon dreadsteed (2026-12-27). render_dreadsteed.py <run|stand|ride|sit> <out.png> [samples] [scale%] (ride, sit: with Galahad)
The body is the game's felsteed (Nightmare.m2: the dreadsteed's own file can't be staged), colours by hand; new armour, moon crest,
violet and gold fire on mane, tail and hooves, and a trail of glowing crescent hoofprints. Needs m2x.py, m2anim.py in /tmp/wmo and Nightmare.npz."""
import math, sys
import numpy as np, cv2
sys.path.insert(0, '/tmp/wmo')
import m2x, m2anim, bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
WHAT, OUT = sys.argv[1], sys.argv[2]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 24; PCT = int(sys.argv[4]) if len(sys.argv) > 4 else 100
RUN = WHAT in ('run', 'ride'); RIDER = WHAT in ('ride', 'sit'); rng = np.random.default_rng(7)
M = m2anim.M2(m2x.find('Nightmare')); F0 = np.load('/tmp/mount/Nightmare.npz')['F']; R = M.V

def bones(anim, frac):
    ai = [i for i, a in enumerate(M.anims) if a[0] == anim][0]; t = M.anims[ai][2] + (M.anims[ai][3] - M.anims[ai][2]) * frac; Ms = []
    for par, tr, piv in M.bones:
        T = M.val(tr[0], ai, t, 12, '<3f', np.zeros(3)); q = m2anim.qmat(M.val(tr[1], ai, t, 16, '<4f', np.array([0, 0, 0, 1.]))) * M.val(tr[2], ai, t, 12, '<3f', np.ones(3))
        m = np.eye(4); m[:3, :3] = q; m[:3, 3] = piv + T - q @ piv; Ms.append(Ms[par] @ m if par >= 0 else m)
    return np.array(Ms)
B = bones(5, .8) if RUN else bones(0, .2)
P = sum(M.W[:, k:k + 1] * (np.einsum('nij,nj->ni', B[M.I[:, k]][:, :3, :3], R) + B[M.I[:, k]][:, :3, 3]) for k in range(4))
at = lambda b, p: (B[b][:3, :3] @ np.asarray(p, float)) + B[b][:3, 3]
turn = lambda b, d: B[b][:3, :3] @ np.asarray(d, float)
# hair cards out: the mane and tail become fire
c = R[F0].mean(1); tail = np.where(c[:, 2] > 1.0, c[:, 0] < -.82, c[:, 0] < -.97)
mane = (c[:, 0] < 1.66) & (c[:, 0] > .5) & (c[:, 2] > np.interp(c[:, 0], [.55, .78, 1.13, 1.55], [2.0, 2.10, 2.37, 2.43]) + .004) & (np.abs(c[:, 1]) < .1)
F = F0[~(tail | mane)]
# weld, normals, then subdivide so that armour edges can be drawn on the low body
def normals(V):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); _, w = np.unique(R.round(3), axis=0, return_inverse=True); w = w.ravel(); s = np.zeros((w.max() + 1, 3))
    for k in range(3): np.add.at(s, w[F[:, k]], n)
    s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9; return s[w]
NP, NR = normals(P), normals(R)
A = np.concatenate([R, P, NP, NR], 1); T = F
for _ in range(4):
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel(); n = len(T); mid = len(A) + inv
    A = np.concatenate([A, (A[u[:, 0]] + A[u[:, 1]]) / 2]); a, b, d = mid[:n], mid[n:2 * n], mid[2 * n:]
    T = np.concatenate([np.stack(q, 1) for q in ((T[:, 0], a, d), (a, T[:, 1], b), (d, b, T[:, 2]), (a, b, d))])
r, p, npz, nr = A[:, :3], A[:, 3:6].copy(), A[:, 6:9], A[:, 9:12]; npz = npz / (np.linalg.norm(npz, axis=1)[:, None] + 1e-9)
x, y, z = r.T; ay = np.abs(y)
VIOLET, PLUM, GOLD, DARK = np.array([.22, .035, .50]), np.array([.55, .03, .22]), np.array([.90, .56, .13]), np.array([.045, .026, .085])
col = np.tile(DARK, (len(r), 1)) * (1 + .5 * np.clip(nr[:, 2:3], 0, 1)); met = np.zeros(len(r)); rou = np.full(len(r), .38); dis = np.zeros(len(r))
def plate(f, body, h, trim=.032, metal=0., rough=.5):
    """f>0 inside, about a distance"""
    i = f > 0; t = i & (f < trim); col[i] = body[i] if body.ndim == 2 else body; met[i] = metal; rou[i] = rough; dis[i] = h
    col[t] = GOLD; met[t] = .95; rou[t] = .24; dis[t] = h + .018
body = np.minimum.reduce([x + .74, .66 - x])
hem = 1.30 - .10 * np.abs(np.sin((x + .74) / 1.40 * math.pi * 6))                    # scalloped hem
stripe = (np.floor((x + .74) / 1.40 * 6).astype(int) % 2 == 0)[:, None]
plate(np.minimum(body, z - hem), np.where(stripe, VIOLET, PLUM), .022)
plate(np.minimum.reduce([.42 - np.hypot((x - .93) * .95, z - 1.50), z - 1.16, x - .58]), np.array([.10, .05, .17]), .05, .045, .9, .28)      # shoulder plate
s = (x - .92) * .72 + (z - 1.95) * .70                                                 # along the neck
neck = np.minimum.reduce([s + .02, .47 - s, z - (1.93 + (x - .95) * .30) + .0, x - .70]); band = np.floor((s + .02) / .098); fb = ((s + .02) / .098) % 1
i = (neck > 0) & (x < 1.52); col[i] = np.where((fb < .26)[:, None], GOLD, np.array([.11, .055, .19]))[i]; met[i] = .92; rou[i] = .27; dis[i] = (.022 + .028 * (1 - fb))[i]
face = np.minimum.reduce([x - 1.57, z - (2.17 - (x - 1.55) * 1.02), 2.50 - z, .16 - ay + .02]); eye = np.hypot(x - 1.72, z - 2.12); face = np.minimum(face, np.where(ay > .06, eye - .055, 9))
plate(face, np.array([.11, .055, .19]), .024, .028, .9, .27)
sad = np.minimum.reduce([.36 - np.abs(x - .13), .30 - ay, z - 1.70]); i = sad > 0
col[i] = np.where((sad < .035)[:, None], GOLD, np.array([.13, .03, .07]))[i]; rou[i] = .45; met[i] = np.where(sad < .035, .9, 0)[i]; dis[i] = (.055 + .15 * (np.abs(x - .13) / .36) ** 3 * np.clip(1 - ay / .30, 0, 1))[i]
hoof = z < .17; col[hoof] = GOLD * .8; met[hoof] = .9; rou[hoof] = .3
strap = np.abs(z - 1.50 - .02 * np.sin(x * 4)) < .022; i = strap & (body > .03) & (dis == .022); col[i] = GOLD; met[i] = .9; dis[i] = .04
p += npz * dis[:, None]

bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.cycles.max_bounces = 4
S.render.resolution_x, S.render.resolution_y = (1500, 860) if RUN else (860, 860); S.render.resolution_percentage = PCT; S.view_settings.view_transform = 'Standard'
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; b = W.node_tree.nodes['Background']; b.inputs[0].default_value = (.045, .032, .13, 1); b.inputs[1].default_value = 1.1
def mat(c, rough=.6, metal=0., emit=0.):
    m = bpy.data.materials.new('m'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*c, 1); q.inputs['Roughness'].default_value = rough; q.inputs['Metallic'].default_value = metal
    if emit: q.inputs['Emission Color'].default_value = (*c, 1); q.inputs['Emission Strength'].default_value = emit
    return m
def mesh(V, F, ms, idx=None, smooth=False):
    me = bpy.data.meshes.new('x'); me.from_pydata([tuple(map(float, q)) for q in V], [], [tuple(map(int, f)) for f in F]); me.update()
    for m in ms: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, 'i'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('x', me); bpy.context.collection.objects.link(o); return o
def tube(path, rad, n=10):
    path = np.asarray(path, float); rad = rad if hasattr(rad, '__len__') else [rad] * len(path); V, Fc = [], []; a = None
    for i, (q, rr) in enumerate(zip(path, rad)):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9
        a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)) if a is None else a - d * (a @ d); a /= np.linalg.norm(a); c = np.cross(d, a)
        V += [q + rr * (math.cos(t) * a + math.sin(t) * c) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(len(path) - 1): Fc += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    return V, Fc
gold = mat(GOLD, .25, .95); glow = mat((1., .70, .24), .3, 0, 2.2)
me = bpy.data.meshes.new('steed'); me.from_pydata(p.tolist(), [], T.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
for nm, v in (('col', col), ('mr', np.stack([met, rou, met * 0], 1))):
    a = me.color_attributes.new(nm, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([v, np.ones((len(v), 1))], 1).astype('f').ravel())
m = mat((1, 1, 1)); nt = m.node_tree; q = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; nt.links.new(a.outputs[0], q.inputs['Base Color'])
a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'mr'; sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(a.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], q.inputs['Metallic']); nt.links.new(sp.outputs[1], q.inputs['Roughness'])
me.materials.append(m); bpy.context.collection.objects.link(bpy.data.objects.new('steed', me))
near = lambda x0, y0, z0: np.argmin((r[:, 0] - x0) ** 2 + (r[:, 1] - y0) ** 2 + (r[:, 2] - z0) ** 2)
def crescent(R0, th, n=40, cut=50):
    o = [(R0 * math.cos(t), R0 * math.sin(t)) for t in np.linspace(math.radians(cut), math.radians(360 - cut), n)]; c = R0 * .42; r2 = R0 * .80; a0 = math.atan2(o[0][1], o[0][0] - c)
    i = [(c + r2 * math.cos(t), r2 * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, n)]; i[0], i[-1] = o[0], o[-1]; V = [(u, h, v) for h in (-th, th) for u, v in o + i]; m = 2 * n
    return np.array(V), [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(m + k + 1, m + k, m + n + k, m + n + k + 1) for k in range(n - 1)] + [(k + 1, k, m + k, m + k + 1) for k in range(n - 1)] + [(n + k, n + k + 1, m + n + k + 1, m + n + k) for k in range(n - 1)]
# horns, the moon on the brow, spikes on the neck and the croup, a moon on each shoulder
for sd in (-1, 1):
    pts = [at(43, (1.66 - .10 * t - .34 * t * t, sd * (.10 + .20 * math.sin(t * 2.2)), 2.36 + .42 * t + .06 * t * t)) for t in np.linspace(0, 1, 18)]; mesh(*tube(pts, np.linspace(.050, .004, 18), 12), [gold], smooth=True)
V, Fc = crescent(.15, .018); ca, sa = math.cos(-1.05), math.sin(-1.05); mesh([at(43, (1.74 + v[0] * ca - v[2] * sa * -1, v[1], 2.56 + v[0] * -sa * 1 + v[2] * ca)) for v in V], Fc, [glow])
for k, (sx, sz) in enumerate([(.80, 2.02), (.93, 2.13), (1.06, 2.24), (1.20, 2.31), (1.34, 2.35)]):
    j = near(sx, 0, sz); n0 = npz[j]; mesh(*tube([p[j] - n0 * .02, p[j] + n0 * .06, p[j] + n0 * .17 + turn(27, (-.05, 0, 0))], [.034, .024, .002], 8), [gold], smooth=True)
for sx in (-.42, -.58, -.70):
    j = near(sx, 0, 2.05); n0 = npz[j]; mesh(*tube([p[j] - n0 * .02, p[j] + n0 * .05, p[j] + n0 * .15 - np.array([.06, 0, 0])], [.036, .026, .002], 8), [gold], smooth=True)
for sd in (-1, 1):
    j = near(.95, sd * .42, 1.52); n0 = npz[j]; up = np.array([0, 0, 1.]) - n0 * n0[2]; up /= np.linalg.norm(up); fr = np.cross(up, n0) * 1.; fr = fr if fr[0] > 0 else -fr; V, Fc = crescent(.17, .014); mesh([p[j] + n0 * (.03 + v[1]) + fr * v[0] + up * v[2] for v in V], Fc, [glow])
# Galahad in the game's riding pose (91) on the saddle's own point: his face, hair and cape textures; plain steel painted over the skin
def rider():
    import struct
    from PIL import Image
    sys.path.insert(0, __file__.rsplit('/', 2)[0] if '/' in __file__ else '..'); import mpq
    raw = mpq.Archive('/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/patch-Z.MPQ').read('Character\\Human\\Male\\HumanMaleHero.m2'); keep = m2x.mpq.read_chain; m2x.mpq.read_chain = lambda *a: raw
    h = m2anim.M2('hero'); m2x.mpq.read_chain = keep; b = h.b; u = lambda o: struct.unpack_from('<II', b, o); n, ov = u(0x44)
    UV = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(n)]); X = h.pose(91, .3) * .90
    seat = B[29] @ np.array([.213, 0, 1.866, 1]); X = X + seat[:3] + np.array([-.02, 0, .02])
    body = np.asarray(Image.open('/tmp/hero/out/galahad_body.png').convert('RGB').resize((1024, 1024), Image.LANCZOS), float) / 255; yy, xx = np.mgrid[0:1024, 0:1024] / 4.; lum = body.mean(2)
    armour = ~((xx < 128) & (yy >= 160)); g = np.clip((lum - .30) * 1.5, .05, 1)[..., None]; g = np.where((yy > 222)[..., None], .62, g); steel = (.12 + g) * np.array([.60, .65, .78]); st = steel.copy()
    for cond in ((yy < 5) & (xx < 128), np.abs(yy - 64) < 3.2, np.abs(yy - 126) < 3, (xx >= 128) & (np.abs(yy - 160) < 3.5), (xx >= 128) & (yy > 222) & (yy < 228)): st[cond & armour] = (g * np.array([.95, .70, .25]))[cond & armour]
    belt = (xx >= 128) & (yy > 86) & (yy < 97); st[belt] = np.array([.23, .12, .06]); cloth = (xx >= 128) & (yy > 97) & (yy < 128); st[cloth] = (g * np.array([.22, .30, .75]))[cloth]
    body[armour] = st[armour]; Image.fromarray((np.clip(body, 0, 1) * 255).astype('u1')).save('/tmp/mount/rider_body.png')
    cl = np.asarray(Image.open('/tmp/hero/out/galahad_cape.png').convert('RGB'), float) / 255; bl = (cl[..., 2] > cl[..., 0] * 1.15) | (cl.mean(2) < .12); k2 = np.clip(cl.mean(2) * 1.9 + .16, 0, 1)[..., None]   # a little brighter for the night
    Image.fromarray((np.clip(np.where(bl[..., None], k2 * np.array([.30, .42, 1.]), cl * 1.2), 0, 1) * 255).astype('u1')).save('/tmp/mount/rider_cape.png')
    def tex(f, rough, metal=0., alpha=False):
        m = mat((1, 1, 1), rough, metal); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); q = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(t.outputs[0], q.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs[1], q.inputs['Alpha'])
        return m
    ms = [tex('/tmp/mount/rider_body.png', .42, .25), tex('/tmp/hero/out/galahad_hair.png', .55, alpha=True), tex('/tmp/mount/rider_cape.png', .75)]
    vo = u(0x4C)[1]; ni, oi = struct.unpack_from('<II', b, vo); nt, ot = struct.unpack_from('<II', b, vo + 8); ns, osub = struct.unpack_from('<II', b, vo + 24)
    idx = np.frombuffer(b, '<u2', ni, oi); tri = np.frombuffer(b, '<u2', nt, ot); fs, mi = [], []
    for k in range(ns):
        f = struct.unpack_from('<10H', b, osub + k * 32)
        if f[0] in (0, 7, 101, 201, 301, 403, 503, 701, 1301, 1504):
            if f[0] == 1504 and f[5] // 3 < 100: continue
            q = idx[tri[f[4]:f[4] + f[5]]].reshape(-1, 3); fs.append(q); mi += [1 if f[0] == 7 else 2 if f[0] == 1504 else 0] * len(q)
    # the cape flows behind him and lies over the horse, never through it
    cp = np.unique(np.concatenate([q for q in fs if len(q) > 2000])); C = X[cp]; top = C[:, 2].max() - .28; dn = np.clip(top - C[:, 2], 0, None)
    if RUN: C[:, 0] -= dn * .85; C[:, 2] += dn * .50 + .05 * np.sin(dn * 7) * np.minimum(dn, .5)
    else: C[:, 0] -= dn * .10
    gx, gy = ((p[:, 0] + 2) / .05).astype(int), ((p[:, 1] + 1) / .05).astype(int); hg = np.full((90, 42), -1.); np.maximum.at(hg, (np.clip(gx, 0, 89), np.clip(gy, 0, 41)), p[:, 2])
    hg = cv2.GaussianBlur(cv2.dilate(hg.astype('f'), np.ones((5, 5))), (0, 0), 1.2); fl = hg[np.clip(((C[:, 0] + 2) / .05).astype(int), 0, 89), np.clip(((C[:, 1] + 1) / .05).astype(int), 0, 41)]
    low = (dn > .25) & (C[:, 2] < fl + .03) & (np.abs(C[:, 1]) < .42); C[low, 2] = fl[low] + .03; X[cp] = C
    o = mesh(X, np.concatenate(fs), ms, mi, True); me = o.data; l = me.uv_layers.new(); v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); w = UV[v].copy(); w[:, 1] = 1 - w[:, 1]; l.data.foreach_set('uv', w.ravel().astype('f'))
    na, oa = u(0xFC); blue = mat((.10, .15, .42), .4, .5); stl = mat((.42, .46, .56), .3, .9)
    def bone_at(bi, q):
        return hb[bi][:3, :3] @ q + hb[bi][:3, 3]
    ai = [k for k, a in enumerate(h.anims) if a[0] == 91][0]; t = h.anims[ai][2] + (h.anims[ai][3] - h.anims[ai][2]) * .3; hb = []
    for par, tr, piv in h.bones:
        T = h.val(tr[0], ai, t, 12, '<3f', np.zeros(3)); q = m2anim.qmat(h.val(tr[1], ai, t, 16, '<4f', np.array([0, 0, 0, 1.]))) * h.val(tr[2], ai, t, 12, '<3f', np.ones(3)); m = np.eye(4); m[:3, :3] = q; m[:3, 3] = piv + T - q @ piv; hb.append(hb[par] @ m if par >= 0 else m)
    for k in range(na):
        aid, bi, _, ax, ay_, az = struct.unpack_from('<Ihh3f', b, oa + k * 48)
        if aid in (5, 6):                                   # shoulder plates, three lames each
            dv = np.argsort(np.linalg.norm(h.V - np.array([ax, ay_, az]), axis=1))[:8]; sd = 1 if ay_ > 0 else -1; c = X[dv].mean(0) + np.array([.01, sd * .055, -.075])
            for lame, (rad, dz) in enumerate(((.165, .0), (.148, -.062), (.128, -.118))):
                V, Fc = [], []; nu, nv = 18, 7
                for a in range(nv):
                    ph = a / (nv - 1) * 1.35
                    for e in range(nu):
                        th = 2 * math.pi * e / nu; V.append(c + np.array([rad * math.sin(ph) * math.cos(th), sd * (.05 + .02 * lame) + rad * math.sin(ph) * math.sin(th) * .95, dz + rad * .80 * math.cos(ph) - .03]))
                for a in range(nv - 1): Fc += [(a * nu + e, a * nu + (e + 1) % nu, (a + 1) * nu + (e + 1) % nu, (a + 1) * nu + e) for e in range(nu)]
                mesh(V, Fc, [stl, gold], [1 if q // nu == nv - 2 else 0 for q in range(len(Fc))], True)
if RIDER: rider()
# the Faire
def tent(x, y, r, h, a, c):
    n = 24; ring = lambda rr, z: [(x + rr * math.cos(t), y + rr * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]; V = ring(r, 0) + ring(r * 1.08, h * .42) + ring(.05, h); F, I = [], []
    for k in range(2):
        for j in range(n): F.append((k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j)); I.append(j // 2 % 2)
    mesh(V, F, [a, c], I); mesh(*tube([(x, y, h), (x, y, h + 1)], .05), [gold])
tp, tq, tc = mat(VIOLET * .55, .7), mat(PLUM * .5, .7), mat((.34, .22, .09), .7)
g = mat((.03, .024, .03), .9); nn = g.node_tree; tx = nn.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 3.; tx.inputs['Detail'].default_value = 8; bp = nn.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; nn.links.new(tx.outputs[0], bp.inputs['Height']); nn.links.new(bp.outputs[0], nn.nodes['Principled BSDF'].inputs['Normal'])
gc = nn.nodes.new('ShaderNodeTexCoord'); nn.links.new(gc.outputs['Object'], tx.inputs['Vector']); mesh([(-80, -30, 0), (60, -30, 0), (60, 80, 0), (-80, 80, 0)], [(0, 1, 2, 3)], [g])
bulb = mat((1., .62, .22), emit=9)
if RUN:
    tent(-17, 13, 5.5, 9, tp, tq); tent(-7, 17, 5, 8.6, tq, tc); tent(-29, 13, 6, 9, tp, tc); wire = [(-24 + 26 * t, 8.5 - 0 * t, 5.4 - 3.4 * t * (1 - t)) for t in np.linspace(0, 1, 24)]
else:
    tent(-5, 14, 5, 8.5, tp, tq); tent(6.5, 16, 5.5, 9.5, tq, tc); wire = [(-9 + 18 * t, 8, 5.4 - 3.6 * t * (1 - t)) for t in np.linspace(0, 1, 18)]
for w in wire: mesh(*tube([(w[0], w[1], w[2] + k) for k in (-.09, -.05, .05, .09)], [.02, .08, .08, .02], 8), [bulb])
def light(q, e, c, rad=.3):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = rad; o = bpy.data.objects.new('l', l); o.location = tuple(map(float, q)); bpy.context.collection.objects.link(o)
# the trail: crescent hoofprints that fade from gold to violet, on a path that bends away
hoofs = [at(b, (hx, hy, .06)) for b, hx, hy in ((65, .87, .21), (66, .87, -.21), (69, -.70, .21), (70, -.70, -.21))]
prints = []
if RUN:
    k = 0; d = .15
    while d < 15:
        for off, sd in ((0, 1), (.42, -1)):
            q = d + off; bend = .020 * q * q; hd = math.atan2(-.040 * q, 1.); prints.append((-.35 - q, bend + sd * .20 * math.cos(hd), hd, q / 15.5))
        d += 1.02; k += 1
    lo = np.array([1.0, .74, .26]); mi = np.array([.95, .22, .52]); hi = np.array([.34, .10, .85])
    for (qx, qy, hd, f) in prints:
        cc = lo + (mi - lo) * min(1, f / .35) if f < .35 else mi + (hi - mi) * min(1, (f - .35) / .4); V, Fc = crescent(.25, .004, 26, 38); ca, sa = math.cos(math.pi + hd), math.sin(math.pi + hd)
        mesh([(qx + v[0] * ca - v[2] * sa, qy + v[0] * sa + v[2] * ca, .014 + v[1]) for v in V], Fc, [mat(cc, .5, 0, 2.0 * (1 - f) ** 1.2 + .15)])
        if f < .5: light((qx, qy, .16), 5 * (1 - f * 2) + .6, tuple(cc), .1)
for h in hoofs: light(h + np.array([-.1, 0, .12]), 16, (1, .55, .5), .12)
light(at(27, (1.15, 0, 2.62)), 9 if RIDER else 22, (.75, .35, 1), .2)
if RIDER: light((2.2, -2.6, 3.6), 150, (1, .88, .76), .6); light(P[np.argmin(R[:, 0])] + np.array([0, 0, .3]), 22, (.85, .3, .8), .2)
if RUN: light((5, -5, 5.5), 1300, (1, .86, .72), 1.2); light((-3, -5, 4), 420, (.62, .48, 1), 1.5); light((-2, 6, 4.5), 700, (.85, .5, 1), 1.); tgt, cam, lens = (-1.45, .35, 1.22), (4.9, -6.2, 2.75), 34
else: light((3.5, -5, 5.5), 1200, (1, .86, .72), 1.2); light((-5, -3, 4), 420, (.62, .48, 1), 1.5); light((0, 5, 4.5), 500, (.85, .5, 1), 1.); tgt, cam, lens = (.12, 0, 1.42), (3.1, -5.6, 1.75), 40
if RIDER: tgt, cam, lens = ((-1.05, .35, 1.50), (4.7, -6.2, 2.9), 36) if RUN else ((.12, 0, 1.66), (3.2, -5.6, 2.3), 42)
c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); o.location = cam; o.rotation_euler = (Vector(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); S.camera = o
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)

# the fire, as the game does it: many small additive pictures, coloured by age
img = cv2.imread(OUT).astype(np.float32)[..., ::-1] / 255; H, Wd = img.shape[:2]; acc = np.zeros_like(img); dg = bpy.context.evaluated_depsgraph_get(); eyep = Vector(cam)
def sprite(seed, n=72):
    g = np.random.default_rng(seed); yy, xx = np.mgrid[0:n, 0:n] / (n - 1.); no = cv2.resize(g.random((6, 6)).astype('f'), (n, n), interpolation=cv2.INTER_CUBIC) - .5; xx = xx + no * .28 * (1 - yy); w = .07 + .30 * np.sin(np.clip(yy, 0, 1) ** 1.5 * math.pi) ** .8
    return (np.clip(1 - ((xx - .5) / w) ** 2, 0, 1) ** 1.5 * np.clip(yy * 5, 0, 1) * np.clip((1 - yy) * 5, 0, 1)).astype(np.float32)
SP = [sprite(k) for k in range(14)]; yy, xx = np.mgrid[0:64, 0:64] / 31.5 - 1; BALL = np.clip(1 - np.hypot(xx, yy), 0, 1).astype(np.float32) ** 2.2
CK = [0, .22, .55, 1]; CC = np.array([[1., .66, .20], [1., .28, .30], [.72, .10, .66], [.26, .07, .86]])
ramp = lambda u: np.array([np.interp(u, CK, CC[:, k]) for k in range(3)])
def put(q, size, colr, a, tex=None, ang=0.):
    global acc
    v = Vector(tuple(map(float, q))); s = world_to_camera_view(S, o, v)
    if s.z < .2 or not (-.1 < s.x < 1.1 and -.1 < s.y < 1.1): return
    dd = v - eyep; hit, loc, *_ = S.ray_cast(dg, eyep, dd.normalized(), distance=max(dd.length - .10, .1))
    if hit: return
    px = max(3, int(size * lens / 36 * Wd / s.z)); t = BALL if tex is None else tex
    if tex is not None and ang: t = cv2.warpAffine(t, cv2.getRotationMatrix2D((35.5, 35.5), ang, 1), (72, 72))
    t = cv2.resize(t, (px, px), interpolation=cv2.INTER_AREA if px < 72 else cv2.INTER_LINEAR); cx, cy = int(s.x * Wd - px / 2), int((1 - s.y) * H - px / 2); x0, y0, x1, y1 = max(cx, 0), max(cy, 0), min(cx + px, Wd), min(cy + px, H)
    if x1 > x0 and y1 > y0: acc[y0:y1, x0:x1] += t[y0 - cy:y1 - cy, x0 - cx:x1 - cx, None] * (np.asarray(colr) * a).astype(np.float32)
def flame(src, n, wind, size, life=1., spread=.10, a=.30):
    for _ in range(n):
        u = rng.random() ** 1.25; q = np.asarray(src) + np.asarray(wind) * u * life + rng.normal(0, spread, 3) * (.25 + u); q[2] = max(q[2], .03)
        w = np.asarray(wind, float); s0 = world_to_camera_view(S, o, Vector(tuple(q))); s1 = world_to_camera_view(S, o, Vector(tuple(q + w * .1))); ang = math.degrees(math.atan2((s1.y - s0.y) * H, (s1.x - s0.x) * Wd)) - 90 + rng.normal(0, 16)
        put(q, size * (1.1 - .75 * u), ramp(min(1, u * 1.05)), a * (1 - u) ** .7 + .03, SP[rng.integers(14)], ang)
def carry(q):                                           # a point beside the tail in the standing model, moved with the pose
    t = np.unique(F0[tail]); d = np.linalg.norm(R[t] - q, axis=1); k = t[np.argsort(d)[:6]]; w = 1 / (np.linalg.norm(R[k] - q, axis=1) + .03); w /= w.sum()
    return sum(wi * sum(M.W[v, n] * (B[M.I[v, n]][:3, :3] @ q + B[M.I[v, n]][:3, 3]) for n in range(4)) for v, wi in zip(k, w))
back = -1. if RUN else 0.
for h in hoofs:
    flame(h + np.array([0, 0, .03]), 90, (back * 1.0 - .05, 0, .38), .30, 1., .05, .15); put(h, .8, (.6, .16, .6), .22)
crest = [(1.62, 2.44), (1.50, 2.43), (1.38, 2.41), (1.25, 2.38), (1.12, 2.35), (1.0, 2.25), (.88, 2.16), (.76, 2.06), (.66, 2.01)]
for (sx, sz) in crest:
    j = near(sx, 0, sz); flame(p[j], 105, np.array([(-.80 if RUN else -.30), 0, .34 if RUN else .46]), .33, 1., .05, .080)
kn = np.array([(-.86, 1.80), (-.96, 1.60), (-1.02, 1.35), (-1.08, 1.05), (-1.12, .75), (-1.22, .50), (-1.42, .25)]); tt = np.linspace(0, 6, 34)
spine = np.array([carry(np.array([np.interp(t, range(7), kn[:, 0]), 0, np.interp(t, range(7), kn[:, 1])])) for t in tt]); ker = np.ones(7) / 7; spine = np.stack([np.convolve(np.pad(spine[:, k], 3, 'edge'), ker, 'valid') for k in range(3)], 1)
for k in range(len(spine) - 1):
    d = spine[k + 1] - spine[k]; d /= np.linalg.norm(d) + 1e-9; flame(spine[k], 40, d * .55 + np.array([back * .35, 0, .12]), .34 - .003 * k, .9, .055 + .0022 * k, .068)
for sd in (-1, 1): e = at(43, (1.745, sd * .125, 2.12)); put(e, .13, (1., .75, .3), 1.4); put(e, .34, (.9, .3, .6), .5); flame(e, 12, (back * .5, 0, .10), .10, .6, .01, .3)
for (qx, qy, hd, f) in prints:
    cc = ramp(min(1, f * 1.5)); put((qx, qy, .05), 1.0, cc, .20 * (1 - f)); flame((qx, qy, .04), int(26 * (1 - f) ** 2), (-.10, 0, .36), .24, 1., .09, .20 * (1 - f))
    for _ in range(int(9 * (1 - f)) + 1): put((qx + rng.normal(0, .35), qy + rng.normal(0, .22), abs(rng.normal(.25, .3)) + .03), .03 + .03 * rng.random(), cc, 1.1 * (1 - f) + .2)
gl = cv2.resize(acc, (Wd // 4, H // 4), interpolation=cv2.INTER_AREA); gl = cv2.resize(cv2.GaussianBlur(gl, (0, 0), 9 * Wd / 1500), (Wd, H)); acc = acc + gl * .35
out = 1 - (1 - np.clip(img, 0, 1)) * np.exp(-acc * 1.25)
cv2.imwrite(OUT, (np.clip(out, 0, 1) * 255).astype('u1')[..., ::-1])
