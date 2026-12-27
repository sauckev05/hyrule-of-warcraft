"""Concept: a card player out in the world: a small inn table, two chairs, the player seated on one side (user, 2026-12-27).
render_table.py <out.png> [samples] [scale%] [empty]. Shapes are the game's own (InnTableTiny, GeneralMedChair01, Candle01, HumanMale and
the hero's body in the chair-sitting clip 103); colours by hand, Galahad's face, hair and cape are his textures. Needs /tmp/wmo and /tmp/hero."""
import math, os, struct, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, '/tmp/wmo'); sys.path.insert(0, os.path.join(H, '..'))
import m2x, m2anim, mpq, bpy
from mathutils import Vector
from PIL import Image
OUT = sys.argv[1]; SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 24; PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 100; EMPTY = 'empty' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.cycles.max_bounces = 4
S.render.resolution_x, S.render.resolution_y = 1400, 860; S.render.resolution_percentage = PCT; S.view_settings.view_transform = 'Standard'
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; b = W.node_tree.nodes['Background']; b.inputs[0].default_value = (.055, .075, .15, 1); b.inputs[1].default_value = 1.5
def mat(col, rough=.7, metal=0., emit=0., noise=0., scale=6., image=None, alpha=False):
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emit: p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = emit
    if image:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); nt.links.new(t.outputs[0], p.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs[1], p.inputs['Alpha'])
    if noise:
        c = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8; nt.links.new(c.outputs['Object'], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
        r.color_ramp.elements[0].color = (*[x * (1 - noise) for x in col], 1); r.color_ramp.elements[1].color = (*[min(1, x * (1 + noise)) for x in col], 1); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], p.inputs['Base Color'])
        u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .4; nt.links.new(n.outputs[0], u.inputs['Height']); nt.links.new(u.outputs[0], p.inputs['Normal'])
    return m
def mesh(V, F, ms, idx=None, uv=None, smooth=False):
    me = bpy.data.meshes.new('x'); me.from_pydata([tuple(map(float, q)) for q in V], [], [tuple(map(int, f)) for f in F]); me.update()
    for m in ms: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, 'i'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if uv is not None:
        l = me.uv_layers.new(); v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); w = np.asarray(uv)[v].copy(); w[:, 1] = 1 - w[:, 1]; l.data.foreach_set('uv', w.ravel().astype('f'))
    o = bpy.data.objects.new('x', me); bpy.context.collection.objects.link(o); return o
def put(V, x, y, z, o): c, s = math.cos(o), math.sin(o); return np.c_[V[:, 0] * c - V[:, 1] * s + x, V[:, 0] * s + V[:, 1] * c + y, V[:, 2] + z]
def box(x0, x1, y0, y1, z0, z1): return [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
wood, dark = mat((.30, .155, .065), .55, noise=.45, scale=9), mat((.17, .085, .04), .6, noise=.4, scale=9)
def thing(name, m, x, y, z, o, k=1.):
    p = m2x.find(name); f = '/tmp/mount/%s.npz' % name; m2x.extract(p, f); d = np.load(f); V = m2anim.M2(p).V; mesh(put(V * k, x, y, z, o), d['F'], [m] * 8, np.minimum(d['M'], 7)); return V
SEAT = 1.17                                                 # the chairs' places from the middle of the table
thing('InnTableTiny', wood, 0, 0, 0, math.pi / 2, .84)
thing('GeneralMedChair01', dark, -SEAT, 0, .10, 0, .86); thing('GeneralMedChair01', dark, SEAT, 0, .10, math.pi, .86)
TOP = .94
# the people, in the game's own clip for sitting on a chair
def body(kind, x, o, clip, tex, hair, cape, sets, scale=1.):
    if kind == 'hero':
        raw = mpq.Archive('/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/patch-Z.MPQ').read('Character\\Human\\Male\\HumanMaleHero.m2'); keep = m2x.mpq.read_chain; m2x.mpq.read_chain = lambda *a: raw; h = m2anim.M2('h'); m2x.mpq.read_chain = keep
    else: h = m2anim.M2(m2x.find(kind))
    b = h.b; u = lambda q: struct.unpack_from('<II', b, q); n, ov = u(0x44); UV = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(n)]); X = put(h.pose(clip, .4) * scale, x, 0, 0, o)
    vo = u(0x4C)[1]; ni, oi = struct.unpack_from('<II', b, vo); nt, ot = struct.unpack_from('<II', b, vo + 8); ns, osub = struct.unpack_from('<II', b, vo + 24); idx = np.frombuffer(b, '<u2', ni, oi); tri = np.frombuffer(b, '<u2', nt, ot); fs, mi, have = [], [], []
    for k in range(ns):
        f = struct.unpack_from('<10H', b, osub + k * 32); have.append(f[0])
        if f[0] in sets and not (f[0] == 1504 and f[5] // 3 < 100):
            q = idx[tri[f[4]:f[4] + f[5]]].reshape(-1, 3); fs.append(q); mi += [sets[f[0]]] * len(q)
    print(kind, 'parts', sorted(set(have))); mesh(X, np.concatenate(fs), [tex, hair, cape], mi, UV, True); return X
def paint(name, main, trim, glow=False):
    a = np.asarray(Image.open('/tmp/hero/out/galahad_body.png').convert('RGB').resize((1024, 1024), Image.LANCZOS), float) / 255; yy, xx = np.mgrid[0:1024, 0:1024] / 4.; lum = a.mean(2); skin = ((xx < 128) & (yy >= 128)); g = np.clip((lum - .25) * 1.3, .10, 1)[..., None]
    c = g * np.array(main); t = np.zeros((1024, 1024), bool)
    for q in ((yy < 5) & (xx < 128), np.abs(yy - 122) < 5, (xx >= 128) & (np.abs(yy - 92) < 5), (xx >= 128) & (yy > 219) & (yy < 226), (xx > 185) & (xx < 199) & (yy < 90)): t |= q
    c[t] = (g * np.array(trim))[t]; a = np.where(skin[..., None], a, c); p = '/tmp/mount/%s.png' % name; Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).save(p); return p
none = mat((.1, .1, .1))
body('HumanMale', -SEAT - .16, 0, 103, mat((1, 1, 1), .7, image=paint('player', (.42, .20, .62), (.95, .68, .22))), mat((.55, .53, .50), .8), none, {0: 0, 3: 1, 102: 1, 202: 1, 302: 1, 401: 0, 501: 0, 701: 0, 1302: 0})
if not EMPTY:
    body('hero', SEAT + .16, math.pi, 103, mat((1, 1, 1), .42, .3, image=paint('hero_steel', (.62, .67, .80), (.95, .70, .25))), mat((1, 1, 1), .55, image='/tmp/hero/out/galahad_hair.png', alpha=True), mat((1, 1, 1), .8, image='/tmp/hero/out/galahad_cape.png', alpha=True), {0: 0, 7: 1, 101: 0, 201: 0, 301: 0, 401: 0, 501: 0, 701: 0, 1301: 0, 1504: 2})
# the game on the table: a small board, cards, the deck, a candle
R = [(.80, .77, .70), (.22, .75, .22), (.24, .52, 1.), (.62, .32, 1.), (1., .55, .15)]; K = [(.48, .25, .11), (.12, .38, .22), (.49, .11, .11), (.12, .29, .53), (.29, .16, .53), (.22, .28, .29), (.54, .35, .05), (.36, .08, .33)]
v, f = box(-.40, .40, -.40, .40, TOP, TOP + .012); mesh(v, f, [mat((.04, .16, .09), .8)])
rng = np.random.default_rng(4)
def cardat(x, y, z, a, rim, col, w=.082):
    for g, m in ((w, mat(rim, .5)), (w * .78, mat(col, .5))):
        q = np.array([(-g, -g), (g, -g), (g, g), (-g, g)]); c, s = math.cos(a), math.sin(a); d = .004 if m and g == w else .007
        mesh([(x + u * c - t * s, y + u * s + t * c, z + d) for u, t in q], [(0, 1, 2, 3)], [m])
for i in range(16):
    if rng.random() < .68: cardat(-.285 + .19 * (i % 4), -.285 + .19 * (i // 4), TOP + .012, 0, (.16, .42, .85) if rng.random() < .5 else (.75, .16, .10), K[rng.integers(8)])
def hand(x, side, z):                                       # a fan held before him
    for k in range(5):
        a = (k - 2) * .20; w, hgt = .055, .085; P = np.array([(-w, 0), (w, 0), (w, 2 * hgt), (-w, 2 * hgt)]); c, s = math.cos(a), math.sin(a); pts = [(x + side * (.02 + .004 * k), -(u * c + t * s) - .0, z + (-u * s + t * c)) for u, t in P]
        mesh(pts, [(0, 1, 2, 3)], [mat((.35, .12, .50), .5)])
for s in (-1, 1):
    v, f = box(.55 * s - .06, .55 * s + .06, -.04, .13, TOP, TOP + .07); mesh(v, f, [mat((.35, .12, .50), .5)])
thing('Candle01', mat((.88, .80, .62), .5), 0, -.50, TOP, 0, .5)
fl = np.array([(0, 0, 0), (.022, 0, .035), (0, .022, .035), (-.022, 0, .035), (0, -.022, .035), (0, 0, .11)]) + (0, -.50, TOP + .33); mesh(fl, [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)], [mat((1., .62, .20), emit=14)])
# a small Darkmoon banner beside the table: this is a card player
def tube(p, q, r, m, n=10):
    p, q = np.array(p, float), np.array(q, float); d = q - p; d /= np.linalg.norm(d); a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); c = np.cross(d, a); V = [e + r * (math.cos(t) * a + math.sin(t) * c) for e in (p, q) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]; mesh(V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], [m])
bx, by = -1.25, 1.75; gold = mat((.85, .55, .15), .3, .9); tube((bx, by, 0), (bx, by, 2.75), .045, dark); tube((bx - .55, by, 2.62), (bx + .55, by, 2.62), .032, gold)
xs = np.linspace(-.48, .48, 13); zs = np.linspace(2.60, 1.05, 16); V = [(bx + x, by - .05 + .05 * math.sin(x * 7 + z * 2), z - (.22 * (1 - abs(x) / .48) if j == 15 else 0)) for j, z in enumerate(zs) for x in xs]; F = [(j * 13 + i, j * 13 + i + 1, (j + 1) * 13 + i + 1, (j + 1) * 13 + i) for j in range(15) for i in range(12)]; mesh(V, F, [mat((.24, .06, .42), .8), mat((.50, .05, .22), .8)], [1 if (k % 12) in (0, 1, 10, 11) else 0 for k in range(len(F))], smooth=True)
n = 30; o_ = [(.27 * math.cos(t), .27 * math.sin(t)) for t in np.linspace(math.radians(50), math.radians(310), n)]; a0 = math.atan2(o_[0][1], o_[0][0] - .113); i_ = [(.113 + .216 * math.cos(t), .216 * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, n)]
mesh([(bx + x, by - .13, 1.98 + z) for x, z in o_ + i_], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], [mat((1., .72, .25), .4, .3, .7)])
# a quiet clearing: ground, grass, trees behind
G = 90; gx = np.linspace(-16, 16, G); gy = np.linspace(-9, 26, G); hh = lambda x, y: .10 * math.sin(x * .7 + y * .3) * min(1, math.hypot(x, y) / 5) + .05 * math.sin(y * 1.3) * min(1, math.hypot(x, y) / 6)
mesh([(x, y, hh(x, y) - .01) for y in gy for x in gx], [(j * G + i, j * G + i + 1, (j + 1) * G + i + 1, (j + 1) * G + i) for j in range(G - 1) for i in range(G - 1)], [mat((.055, .075, .035), .95, noise=.5, scale=2.2)], smooth=True)
V, F = [], []
for _ in range(5200):
    x, y = rng.uniform(-9, 9), rng.uniform(-3.6, 13); 
    if math.hypot(x / 2.1, y / 1.2) < 1 and rng.random() < .93: continue
    a, g, l = rng.uniform(0, 6.28), rng.uniform(.10, .32), rng.uniform(-.10, .10); z = hh(x, y) - .02; k = len(V); V += [(x - .014 * math.cos(a), y - .014 * math.sin(a), z), (x + .014 * math.cos(a), y + .014 * math.sin(a), z), (x + l, y + l * .5, z + g)]; F.append((k, k + 1, k + 2))
mesh(V, F, [mat((.10, .15, .055), .9)])
bark, leaf = mat((.10, .065, .045), .95, noise=.4, scale=5), mat((.035, .07, .04), .95, noise=.5, scale=3)
for x, y, s in ((-7, 9, 1.2), (-3.6, 12, 1.4), (1.2, 14, 1.5), (4.6, 10, 1.1), (8.2, 12, 1.4), (-10.5, 13, 1.5), (11, 9, 1.2), (-5.6, 6.2, .9), (6.6, 6.6, .85)):
    tube((x, y, -.2), (x, y, 3.2 * s), .24 * s, bark)
    for t in range(6):
        z0, r0 = (1.6 + t * 1.15) * s, (2.0 - t * .29) * s; m_ = 18; ring = [(x + r0 * (1 + .16 * math.sin(j * 3 + t * 2)) * math.cos(2 * math.pi * j / m_), y + r0 * (1 + .16 * math.sin(j * 5 + t)) * math.sin(2 * math.pi * j / m_), z0 + .10 * math.sin(j * 4)) for j in range(m_)]; mesh(ring + [(x, y, z0 + 2.0 * s)], [(j, (j + 1) % m_, m_) for j in range(m_)], [leaf])
def light(p, e, c, r=.3): l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; q = bpy.data.objects.new('l', l); q.location = p; bpy.context.collection.objects.link(q)
light((0, -.50, TOP + .48), 30, (1, .62, .30), .06); light((.0, -.6, 2.7), 95, (1, .72, .45), .5); light((-4.5, -4, 5), 420, (.55, .65, 1), 1.5); light((4.5, -5, 4), 460, (1, .80, .62), 1.2); light((0, 5, 5), 420, (.55, .5, 1), 1.5)
c = bpy.data.cameras.new('c'); c.lens = 47; o = bpy.data.objects.new('c', c); o.location = (1.0, -5.9, 2.75); o.rotation_euler = (Vector((-.10, 0, 1.18)) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); S.camera = o
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
