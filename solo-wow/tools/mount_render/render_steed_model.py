"""The finished Darkmoon dreadsteed (content/build_dreadsteed.py) in the scene of the approved picture: its own corners, textures, movement and particle numbers, read back from the file.
render_steed_model.py <model folder> <run|stand> <out.png> [samples] [scale%] [light|dark]"""
import math, os, struct, sys
import numpy as np, cv2
D, WHAT, OUT = sys.argv[1:4]; SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 24; PCT = int(sys.argv[5]) if len(sys.argv) > 5 else 100; DAY = len(sys.argv) > 6 and sys.argv[6] == 'light'; RUN = WHAT in ('run', 'behind'); RIDER = WHAT in ('behind', 'sit')
sys.path.insert(0, '/tmp/wmo'); import m2x, m2anim, bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_dreadsteed.py')).read(); cut = lambda a, b: src[src.index(a):src.index(b)]
raw = open(f'{D}/DarkmoonSteed.m2', 'rb').read(); keep = m2x.mpq.read_chain; m2x.mpq.read_chain = lambda *a: raw; M = m2anim.M2('x'); m2x.mpq.read_chain = keep; RAW = bytes(M.b); b = RAW; u = lambda o: struct.unpack_from('<II', RAW, o)
VIOLET, PLUM, GOLD = np.array([.22, .035, .50]), np.array([.55, .03, .22]), np.array([.90, .56, .13]); rng = np.random.default_rng(7); exec(cut("def bones(anim, frac)", "B = bones(5"))
B = bones(5, .80) if RUN else bones(0, .2); P = sum(M.W[:, k:k + 1] * (np.einsum('nij,nj->ni', B[M.I[:, k]][:, :3, :3], M.V) + B[M.I[:, k]][:, :3, 3]) for k in range(4))
exec(cut("bpy.ops.wm.read_factory", "gold = mat(")); gold = mat(GOLD, .25, .95)
b = RAW; n, ov = u(0x44); UV = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(n)]); v = struct.unpack_from('<11I', b, u(0x4C)[1]); I = np.frombuffer(b, '<u2', v[0], v[1]); T = I[np.frombuffer(b, '<u2', v[2], v[3])].reshape(-1, 3); part = np.zeros(len(T), int)
for s in range(v[6]): q = struct.unpack_from('<10H', b, v[7] + s * 32); part[q[4] // 3:(q[4] + q[5]) // 3] = s
def tex(f, kind):
    m = bpy.data.materials.new(f); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{D}/DarkmoonSteed{f}.png'); q = nt.nodes['Principled BSDF']
    if kind == 'lit': nt.links.new(t.outputs[0], q.inputs['Base Color']); q.inputs['Roughness'].default_value = .7; q.inputs['Specular IOR Level'].default_value = .15; return m
    e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(t.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.; out = nt.nodes['Material Output']
    if kind == 'glow': nt.links.new(e.outputs[0], out.inputs[0]); return m
    mix, tr = nt.nodes.new('ShaderNodeMixShader'), nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(t.outputs[1], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(e.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0]); return m
def put_mesh(k, m):
    F = T[part == k]; o = mesh(P, F, [m], None, True); me = o.data; l = me.uv_layers.new(); w = UV[F.ravel()].copy(); w[:, 1] = 1 - w[:, 1]; l.data.foreach_set('uv', w.ravel().astype('f')); return o
put_mesh(0, tex('Skin', 'lit')); put_mesh(1, tex('Skin', 'glow')); put_mesh(2, tex('Tail', 'glow')); flames = put_mesh(3, tex('Mane', 'cards')); bulb = None
if RIDER: p = P; __file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x.py'); exec(cut('def rider():', 'if RIDER: rider()')); rider()
exec(cut("# the Faire", "# the trail")); S.cycles.transparent_max_bounces = 16
hoofs = []; lit_ = cut("if RUN: light((5,", "S.render.filepath = OUT").replace('if RIDER:', 'if False:')
if WHAT == 'behind': lit_ = lit_.replace('c = bpy.data.cameras.new', 'tgt, cam, lens = (1.2, 0, 2.0), (-6.2, 1.1, 4.1), 38\nc = bpy.data.cameras.new', 1)       # the player's own view
exec(lit_)
if DAY: W.node_tree.nodes['Background'].inputs[0].default_value = (.45, .62, .9, 1); q = bpy.data.lights.new('sun', 'SUN'); q.energy = 2.5; so = bpy.data.objects.new('sun', q); so.rotation_euler = (.6, .35, .4); bpy.context.collection.objects.link(so)
S.render.filepath = OUT; bpy.ops.render.render(write_still=True); flames.hide_viewport = True
# ---- the particles, from the file's own numbers; the game adds them to the picture
img = cv2.imread(OUT).astype(np.float32)[..., ::-1] / 255; H, Wd = img.shape[:2]; acc = np.zeros_like(img); dg = bpy.context.evaluated_depsgraph_get(); eyep = Vector(cam)
b = RAW; nt_, ot_ = u(0x5C); names = []
for k in range(nt_): q = struct.unpack_from('<4I', b, ot_ + 16 * k); names.append(bytes(b[q[3]:q[3] + q[2] - 1]).decode().split('\\')[-1][:-4])
PICT = {nm: cv2.imread(f'{D}/{nm}.png', cv2.IMREAD_UNCHANGED)[..., 3].astype('f') / 255 for nm in names if nm not in ('DarkmoonSteedSkin', 'DarkmoonSteedTail')}; SPEED = 14. if RUN else 0.
def val(p, f='<f'): i, g, rn, ro, tn, to, vn, vo = struct.unpack_from('<hhIIIIII', b, p); return struct.unpack_from(f, b, vo)[0]
def sprite(q, half, colr, a, t, ang=0., quad=None):
    global acc
    dd = Vector(tuple(map(float, q))) - eyep; hit, *_ = S.ray_cast(dg, eyep, dd.normalized(), distance=max(dd.length - .10, .1)); s = world_to_camera_view(S, o, Vector(tuple(map(float, q))))
    if hit or s.z < .2: return
    if quad is not None: dst = np.array([[w.x * Wd, (1 - w.y) * H] for w in (world_to_camera_view(S, o, Vector(tuple(map(float, c)))) for c in quad)], 'f')
    else: px = half * lens / 36 * Wd / s.z; cx, cy = s.x * Wd, (1 - s.y) * H; ca, sa = math.cos(ang) * px, math.sin(ang) * px; dst = np.array([(cx - ca + sa, cy - sa - ca), (cx + ca + sa, cy + sa - ca), (cx + ca - sa, cy + sa + ca), (cx - ca - sa, cy - sa + ca)], 'f')
    x0, y0 = np.maximum(np.floor(dst.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(dst.max(0)).astype(int) + 1, (Wd, H)); h, w = t.shape
    if x1 <= x0 or y1 <= y0: return
    m = cv2.getPerspectiveTransform(np.array([(0, 0), (w, 0), (w, h), (0, h)], 'f'), dst - np.array([x0, y0], 'f')); acc[y0:y1, x0:x1] += cv2.warpPerspective(t, m, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA)[..., None] * (np.asarray(colr) * a).astype('f')
ne, oe = u(0x13C); DENS = .33 if len(sys.argv) > 7 and sys.argv[7] == 'low' else 1.
for k in range(ne):
    e = oe + k * 0x1F8; fl = struct.unpack_from('<I', b, e + 4)[0]; pos = np.array(struct.unpack_from('<3f', b, e + 8)); bone, tx = struct.unpack_from('<2H', b, e + 0x14); rows, cols = struct.unpack_from('<2H', b, e + 0x30); sheet = PICT[names[tx]]; life, rate, sp, var = (val(e + a) for a in (0xC0, 0xDC, 0x34, 0x50)); ln, wid = val(e + 0xF8), val(e + 0x114)
    mid = struct.unpack_from('<f', b, e + 0x14C)[0]; cs = np.array([[(c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255, (c >> 24) / 255] for c in struct.unpack_from('<3I', b, e + 0x150)]); sz = struct.unpack_from('<3f', b, e + 0x15C); cell = struct.unpack_from('<6H', b, e + 0x168); tile = np.array(sheet.shape) // (rows, cols)
    at = lambda q: B[bone][:3, :3] @ q + B[bone][:3, 3]
    if fl & 0x8000:
        if not RUN: continue
        g = struct.unpack_from('<hhIIIIII', b, e + 0x1DC); ai = [i for i, a in enumerate(M.anims) if a[0] == 5][0]; r0, r1 = struct.unpack_from('<2I', b, g[3] + 8 * ai); tms = struct.unpack_from('<%dI' % g[4], b, g[5]); vs = b[g[7]:g[7] + g[6]]; st, en = M.anims[ai][2:4]; cyc = (en - st) / 1000 / 1.75; now = .80 * cyc; ages = []
        for i in range(r0, r1 + 1):
            if vs[i]:
                t0 = (tms[i] - st) / 1000 / 1.75
                ages += [now - t0 + j * cyc for j in range(0, 12) if 0 <= now - t0 + j * cyc < life]
    else: nlive = int(life * rate * DENS); ages = (rng.random(nlive) * life).tolist()
    for age in ages:
        t = age / life; s_, t_ = (0, t / mid) if t < mid else (1, (t - mid) / (1 - mid)); co = cs[s_] + (cs[s_ + 1] - cs[s_]) * t_; half = sz[s_] + (sz[s_ + 1] - sz[s_]) * t_; c0, c1 = cell[s_ * 3], cell[s_ * 3 + 1]; ce = int(round(c0 + (c1 - c0) * t_)); pic = sheet[ce // cols * tile[0]:(ce // cols + 1) * tile[0], ce % cols * tile[1]:(ce % cols + 1) * tile[1]]
        if fl & 0x1000:
            q = at(pos) + np.array([-SPEED * age, .010 * (SPEED * age) ** 2, 0]); hd = -.020 * SPEED * age; cx, sx = math.cos(hd) * half, math.sin(hd) * half; quad = [q + np.array([a * cx - c_ * sx, a * sx + c_ * cx, 0]) for a, c_ in ((1, 1), (1, -1), (-1, -1), (-1, 1))]; sprite(q + np.array([0, 0, .03]), half, co[:3], co[3], pic, 0, quad); continue
        d = rng.normal(0, .16, 3) + np.array([0, 0, 1]); q = at(pos + np.array([rng.uniform(-.5, .5) * ln, rng.uniform(-.5, .5) * wid, 0])) + d * sp * (1 + var * rng.uniform(-1, 1)) * age; fol = 1. if fl & 0x10 else (min(1, .7) if fl & 0x4000 else 0); q = q + np.array([-SPEED * (1 - fol) * age * .45, 0, 0]); sprite(q, half, co[:3], co[3], pic, 0)
img = np.clip(img + acc, 0, 1); cv2.imwrite(OUT, (img[..., ::-1] * 255).astype('u1')); print('ok', OUT)
