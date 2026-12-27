"""Concept pictures of the championship mount (2026-12-27): horse | beetle. The horse is the armoured warhorse with its own
texture recoloured and new parts (pole, moon); the beetle is the Qiraji beast's plain body with colours by hand, since the armoured
one is in patch.MPQ. render_mounts.py <horse|beetle> <out.png> [samples]. Needs m2x.py and m2anim.py in /tmp/wmo."""
import colorsys, io, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, '/tmp/wmo'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import m2x, m2anim, mpq, bpy
from mathutils import Vector
WHAT, OUT = sys.argv[1], sys.argv[2]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 32
D = '/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
PURPLE, PLUM, GOLD, CREAM = (.17, .035, .33), (.42, .03, .16), (.80, .50, .12), (.86, .80, .68)

def skin():
    im = Image.open(io.BytesIO(mpq.Archive(D + 'patch-Z.MPQ').read('Creature\\WarHorse\\ZeldaScarletWarHorse.blp'))).convert('RGB').resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(im, float) / 255; hsv = np.asarray(im.convert('HSV'), float) / 255; h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    y, x = np.mgrid[0:1024, 0:1024]; out = a.copy()
    cloth = ((h < .035) | (h > .93)) & (s > .45)
    edges = np.array([0, 235, 365, 500, 620, 745, 850, 1024]); odd = np.searchsorted(edges, x, side='right') % 2 == 1
    lum = np.clip(v * 1.25, 0, 1)[..., None]
    out = np.where(cloth[..., None], np.where(odd[..., None], np.array([.42, .13, .72]), np.array([.80, .16, .42])) * lum, out)
    grey = (s < .30) & ~cloth                               # the coat: carousel white; the mane and tail: violet
    mane = (x < 85) & (y < 590)
    out = np.where((grey & ~mane)[..., None], np.clip(.30 + .85 * v, 0, 1)[..., None] * np.array([1, .96, .92]), out)
    out = np.where(mane[..., None], np.clip(v * 2.6 + .12, 0, 1)[..., None] * np.array([.62, .30, .95]), out)
    leather = (h > .035) & (h < .10) & (s > .55); out = np.where(leather[..., None], np.array([.95, .70, .25]) * np.clip(v * 1.15, 0, 1)[..., None], out)
    p = '/tmp/mount/darkmoon_horse.png'; Image.fromarray((np.clip(out, 0, 1) * 255).astype('u1')).save(p); return p

bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.cycles.max_bounces = 4
S.render.resolution_x, S.render.resolution_y = 1000, 860; S.view_settings.view_transform = 'Standard'
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; b = W.node_tree.nodes['Background']; b.inputs[0].default_value = (.07, .05, .16, 1); b.inputs[1].default_value = 1.6
def mat(col, rough=.6, metal=0., emit=0., image=None):
    m = bpy.data.materials.new('m'); m.use_nodes = True; n = m.node_tree; p = n.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emit: p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = emit
    if image:
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); n.links.new(t.outputs[0], p.inputs['Base Color'])
    return m
def mesh(V, F, ms, idx=None, uv=None, smooth=False, at=(0, 0, 0)):
    me = bpy.data.meshes.new('x'); me.from_pydata([tuple(map(float, q)) for q in V], [], [tuple(map(int, f)) for f in F]); me.update()
    for m in ms: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, 'i'))
    if uv is not None:
        l = me.uv_layers.new(); v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); u = np.asarray(uv)[v].copy(); u[:, 1] = 1 - u[:, 1]; l.data.foreach_set('uv', u.ravel().astype('f'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('x', me); o.location = at; bpy.context.collection.objects.link(o); return o
def tube(path, r, n=10):
    V, F = [], []
    for i, (p, rr) in enumerate(zip(path, r if hasattr(r, '__len__') else [r] * len(path))):
        d = np.subtract(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]); d = d / np.linalg.norm(d); a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); c = np.cross(d, a)
        V += [np.add(p, rr * (math.cos(t) * a + math.sin(t) * c)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(len(path) - 1): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    return V, F + [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
gold = mat(GOLD, .28, .9); purple = mat(PURPLE, .55); plum = mat(PLUM, .55); cream = mat(CREAM, .5)
def moon(at, R, yaw=0., glow=1.2):
    n = 40; o = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(math.radians(50), math.radians(310), n)]; c = R * .42; r2 = R * .80
    a0 = math.atan2(o[0][1], o[0][0] - c); i = [(c + r2 * math.cos(t), r2 * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, n)]
    i[0], i[-1] = o[0], o[-1]; V = []
    for th in (-R * .11, R * .11): V += [(x * math.cos(yaw) - th * math.sin(yaw), x * math.sin(yaw) + th * math.cos(yaw), z) for x, z in o + i]
    m = 2 * n; F = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(m + k + 1, m + k, m + n + k, m + n + k + 1) for k in range(n - 1)] + [(k + 1, k, m + k, m + k + 1) for k in range(n - 1)] + [(n + k, n + k + 1, m + n + k + 1, m + n + k) for k in range(n - 1)]
    return mesh(V, F, [mat((1., .72, .25), .3, .6, glow)], at=at)
def light(p, e, col, r=.3):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = p; bpy.context.collection.objects.link(o)
# the Faire behind: striped tents, a string of lights, trodden ground
def tent(x, y, r, h, a, c):
    n = 24; ring = lambda rr, z: [(x + rr * math.cos(t), y + rr * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    V = ring(r, 0) + ring(r * 1.08, h * .42) + ring(.05, h); F, I = [], []
    for k in range(2):
        for j in range(n): F.append((k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j)); I.append(j // 2 % 2)
    mesh(V, F, [a, c], I); mesh(*tube([(x, y, h), (x, y, h + 1)], .05), [gold])
mesh([(-60, -30, 0), (60, -30, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], [mat((.075, .055, .045), .95)])
tent(-6.5, 13, 5, 8.5, purple, plum); tent(6.5, 15, 5.5, 9.5, plum, mat((.75, .5, .16), .6)); tent(0, 24, 5, 8, purple, cream)
bulb = mat((1., .62, .22), emit=9)
for k in range(17):
    t = k / 16; p = (-9 + 18 * t, 8, 5.6 - 5.2 * t * (1 - t) * .8); v, f = tube([(p[0], p[1], p[2] + z) for z in (-.09, -.05, .05, .09)], [.02, .08, .08, .02], 8); mesh(v, f, [bulb])
if WHAT == 'horse':
    p = m2x.find('WarHorse'); V = m2anim.M2(p).pose(0, .15); F, UV, _ = m2anim.mesh('WarHorse'); mesh(V, F, [mat((1, 1, 1), .38, image=skin())], uv=UV, smooth=True)
    px = .42; z = np.linspace(.75, 4.05, 90)
    mesh(*tube([(px, 0, q) for q in z], .055, 14), [gold])
    for a0 in (0, math.pi): mesh(*tube([(px + .062 * math.cos(q * 6 + a0), .062 * math.sin(q * 6 + a0), q) for q in np.linspace(.8, 4.0, 160)], .024, 6), [mat((.55, .12, .75), .35)])
    v, f = tube([(px, 0, q) for q in (3.98, 4.04, 4.12, 4.2)], [.03, .13, .13, .03], 14); mesh(v, f, [gold]); moon((px + .02, 0, 4.62), .42)
    for s in (-1, 1):                                       # ribbons from the pole
        pts = [(px - t * 1.25, s * (.05 + .28 * t), 3.9 - .95 * t + .10 * math.sin(t * 9 + s)) for t in np.linspace(0, 1, 26)]
        V2 = [q for a in pts for q in (a, (a[0], a[1], a[2] - .15))]; mesh(V2, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(25)], [mat((.75, .10, .40) if s > 0 else (.36, .10, .70), .5)], smooth=True)
    light((px, 0, 4.6), 40, (1, .7, .35)); tgt, cam, lens = (.05, 0, 2.42), (4.4, -6.6, 2.3), 41
else:
    p = m2x.find('SilithidTank'); m = m2anim.M2(p); V = m.pose(0, .2) * 1.15; F = np.load('/tmp/mount/SilithidTank.npz')['F']; Z = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    size = np.linalg.norm(V[F].max(1) - V[F].min(1), axis=1); tip = (size < .30) | (Z[:, 2] < .62) | (Z[:, 2] > 3.0); I = np.where(tip, 1, np.where(Z[:, 2] > 1.55, 0, np.where(n[:, 2] > .15, 0, 2)))
    mesh(V, F, [mat((.24, .05, .46), .22, .35), gold, mat((.33, .03, .16), .35, .2)], I)
    moon((-1.05, 0, 3.75), .5, yaw=0); mesh(*tube([(-1.05, 0, 2.6), (-1.05, 0, 3.3)], .05), [gold]); light((-1, -1, 3.8), 40, (1, .7, .35)); tgt, cam, lens = (-.45, .1, 2.0), (5.4, -5.2, 2.7), 42
light((3.5, -5, 5.5), 1150, (1, .86, .68), 1.2); light((-5, -3, 4), 480, (.62, .48, 1), 1.5); light((0, 6, 5), 420, (1, .55, .28), 1.)
c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); o.location = cam; o.rotation_euler = (Vector(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); S.camera = o
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
