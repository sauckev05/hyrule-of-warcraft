"""One hero's ghost (user, 2027-01-01: "continue but make them into ghost") from the game's plain bodies and ordinary armour pieces: who he was shows in the
body, the weapon and the stance; nobody's own look is copied. Needs /tmp/wmo and /tmp/hero. render_ghost.py <name> <out.png> [samples] [scale%]  -> a cut-out (RGBA)"""
import math, os, struct, sys
import numpy as np
sys.path.insert(0, '/tmp/wmo'); import m2x, m2anim, bpy
from mathutils import Vector
from PIL import Image
NAME, OUT = sys.argv[1:3]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 24; PCT = int(sys.argv[4]) if len(sys.argv) > 4 else 100
PLATE = [0, 1301, 404, 504, 803, 903, 1002, 1102, 1202]
W = dict(
 Lothar=dict(body='HumanMale', geo=PLATE + [1505, 102], clip=27, at=.3, tex='plate', right='Sword_2H_Claymore_C_01', shoulder='Shoulder_Plate_B_03', helm='Helm_Plate_B_01Stormwind_HuM', glow=(.45, .75, 1.), yaw=-32),
 Orgrim=dict(body='OrcMale', geo=PLATE + [1501, 106, 702], clip=27, at=.3, tex='plate', right='Hammer_2H_Horde_C_01', shoulder='Shoulder_Plate_Horde_C_05', helm='Helm_Plate_B_04_OrM', glow=(1., .55, .2), yaw=-32),
 Uther=dict(body='HumanMale', geo=PLATE + [1503, 102, 202, 302, 9], clip=27, at=.5, tex='plate', right='Hammer_2H_War_B_01Holy', shoulder='Shoulder_Plate_D_02', glow=(1., .85, .4), yaw=-28),
 Mograine=dict(body='HumanMale', geo=PLATE + [1504], clip=27, at=.1, tex='plate', right='Sword_2H_Broadsword_B_01', shoulder='Shoulder_Plate_D_04', helm='Helm_Plate_D_02_HuM', glow=(1., .3, .2), yaw=-36),
 Medivh=dict(body='HumanMale', geo=[0, 401, 501, 803, 1302, 1506, 102, 202, 302, 5], clip=28, at=.3, tex='robe', right='Stave_2H_Jeweled_D_01', shoulder='Shoulder_Robe_C_02', helm='Helm_Robe_C_02_HuM', glow=(.75, .4, 1.), yaw=-28),
 Illidan=dict(body='NightElfMale', geo=[0, 1301, 403, 501, 902, 1002, 1102, 1202, 1501, 7], clip=25, at=.2, tex='bare', right='Glave_1H_DualBlade_A_01', left='Glave_1H_DualBlade_A_01', helm='Helm_Blindfold_A_01_NiM', glow=(.45, 1., .35), yaw=-30),
 Grom=dict(body='OrcMale', geo=[0, 1301, 403, 503, 902, 1002, 1102, 1202, 1501, 107, 701], clip=27, at=.2, tex='bare', right='Axe_2H_Horde_D_01', shoulder='Shoulder_Leather_Horde_B_03', glow=(1., .2, .15), yaw=-34),
 Durotan=dict(body='OrcMale', geo=[0, 1301, 403, 503, 802, 903, 1002, 1102, 1202, 1503, 105, 702], clip=27, at=.6, tex='fur', right='Axe_2H_Battle_B_01', shoulder='Shoulder_Leather_D_02', glow=(.5, .85, 1.), yaw=-30, wolf=True))[NAME]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.cycles.max_bounces = 3; S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y = 760, 860; S.render.resolution_percentage = PCT; S.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .20, .34, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .3
def ghost(name, image=None, tint=(.55, .80, 1.), rim=.75, bump=0.):
    """pale blue, its edges alight: what the game's see-through body with a glowing skin looks like"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; p = N['Principled BSDF']; p.inputs['Base Color'].default_value = (*tint, 1); p.inputs['Roughness'].default_value = .55
    if image:
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); L.new(t.outputs[0], p.inputs['Base Color'])
    if bump:
        c, n, u = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeTexNoise'), N.new('ShaderNodeBump'); n.inputs['Scale'].default_value = 14; n.inputs['Detail'].default_value = 6; u.inputs['Strength'].default_value = bump; L.new(c.outputs['Object'], n.inputs['Vector']); L.new(n.outputs[0], u.inputs['Height']); L.new(u.outputs[0], p.inputs['Normal'])
    f, e, a, q = N.new('ShaderNodeLayerWeight'), N.new('ShaderNodeEmission'), N.new('ShaderNodeAddShader'), N.new('ShaderNodeMath'); f.inputs[0].default_value = .28; q.operation = 'MULTIPLY'; q.inputs[1].default_value = rim
    e.inputs[0].default_value = (.35, .75, 1., 1); L.new(f.outputs['Facing'], q.inputs[0]); L.new(q.outputs[0], e.inputs[1]); L.new(p.outputs[0], a.inputs[0]); L.new(e.outputs[0], a.inputs[1]); L.new(a.outputs[0], N['Material Output'].inputs[0]); return m
def light_mat(c, k):
    m = bpy.data.materials.new('e'); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = k; nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0]); return m
def mesh(V, F, m, uv=None, smooth=True):
    me = bpy.data.meshes.new('x'); me.from_pydata([tuple(map(float, q)) for q in V], [], [tuple(map(int, f)) for f in F]); me.update(); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if uv is not None:
        l = me.uv_layers.new(); v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); t = np.asarray(uv)[v].copy(); t[:, 1] = 1 - t[:, 1]; l.data.foreach_set('uv', t.ravel().astype('f'))
    o = bpy.data.objects.new('x', me); bpy.context.collection.objects.link(o); return o
def parts(path):
    b = m2x.mpq.read_chain(m2x.ARCS, path); u = lambda o: struct.unpack_from('<II', b, o); n, ov = u(0x44); UV = np.array([struct.unpack_from('<2f', b, ov + k * 48 + 32) for k in range(n)]); v = struct.unpack_from('<8I', b, u(0x4C)[1])
    I = np.frombuffer(b, '<u2', v[0], v[1]); T = np.frombuffer(b, '<u2', v[2], v[3]); subs = [struct.unpack_from('<10H', b, v[7] + k * 32) for k in range(v[6])]
    na, oa = u(0x104); at = {a[0]: (a[1], np.array(a[2:])) for a in (struct.unpack_from('<II3f', b, oa + k * 48) for k in range(na))}
    return UV, [(s[0], I[T[s[4]:s[4] + s[5]]].reshape(-1, 3)) for s in subs], at
def matrices(M, clip, frac, fist):
    def at(aid, frac):
        ai = next(i for i, a in enumerate(M.anims) if a[0] == aid); st, en = M.anims[ai][2], M.anims[ai][3]; t = st + (en - st) * frac; out = []
        for par, tr, piv in M.bones:
            R = m2anim.qmat(M.val(tr[1], ai, t, 16, '<4f', np.array([0, 0, 0, 1.]))) * M.val(tr[2], ai, t, 12, '<3f', np.ones(3)); m = np.eye(4); m[:3, :3] = R; m[:3, 3] = piv + M.val(tr[0], ai, t, 12, '<3f', np.zeros(3)) - R @ piv; out.append(m)
        return out
    L = at(clip, frac)
    if fist:
        C = at(15, 0.); nb, ob = struct.unpack_from('<II', M.b, 0x34); key = [struct.unpack_from('<i', M.b, ob + i * 108)[0] for i in range(nb)]; sub = [False] * nb
        for i in range(nb): sub[i] = 8 <= key[i] <= 17 or (M.bones[i][0] >= 0 and sub[M.bones[i][0]]); L[i] = C[i] if sub[i] else L[i]
    G = []
    for i, (par, _, _) in enumerate(M.bones): G.append(G[par] @ L[i] if par >= 0 else L[i])
    return np.array(G)
skin = lambda M, G: sum(M.W[:, k:k + 1] * (np.einsum('nij,nj->ni', G[M.I[:, k]][:, :3, :3], M.V) + G[M.I[:, k]][:, :3, 3]) for k in range(4))
def cloth(kind):
    """the body's picture: his armour is Galahad's plate in pale blue, the rest is painted plain; the game puts the real armour pictures there"""
    a = np.asarray(Image.open('/tmp/hero/out/galahad_body.png').convert('L').resize((1024, 1024), Image.LANCZOS), float) / 255; yy, xx = np.mgrid[0:1024, 0:1024] / 4.; head = (xx < 128) & (yy >= 160)
    if kind == 'robe': a = .46 + .05 * np.sin(xx * .30) + .02 * np.sin(xx * .9)
    if kind in ('bare', 'fur'):
        b = np.full_like(a, .62); legs = (xx >= 128) & (yy >= 96); b[legs] = .20 + .7 * a[legs]
        if kind == 'fur': top = (xx >= 128) & (yy < 96); b[top] = (.40 + .22 * np.sin(yy * 1.3 + 3 * np.sin(xx * .5)))[top]
        a = b
    a = np.where(head, .68, np.clip(a * 1.15, .06, 1)); rgb = np.stack([a * .60, a * .84, a], 2); p = '/tmp/ghost/%s.png' % kind; Image.fromarray((np.clip(rgb, 0, 1) * 255).astype('u1')).save(p); return p
M = m2anim.M2(m2x.find(W['body'])); UV, subs, at = parts(m2x.find(W['body'])); G = matrices(M, W['clip'], W['at'], True); P = skin(M, G); base = min(P[f][..., 2].min() for g, f in subs if g in W['geo'])
body, hair, cape, metal = ghost('body', cloth(W['tex'])), ghost('hair', None, (.75, .88, 1.)), ghost('cape', None, (.38, .62, .92), bump=.25), ghost('metal', None, (.50, .70, .95), bump=.12)
solid = [0]
for g, f in subs:
    if g in W['geo']:
        mesh(P, f, cape if 1500 < g < 1600 and len(f) > 12 else hair if 0 < g < 400 else body, UV)
def item(stem, slot, m, flip=False):
    p = next((n for n in m2x.NAMES if n.lower().endswith('\\' + stem.lower() + '.m2')), None)
    if not p: print('missing', stem); return
    bone, pos = at[slot]; X = m2anim.M2(p).V; d = parts(p)[1]; Q = (np.c_[X + pos, np.ones(len(X))] @ G[bone].T)[:, :3]
    for _, f in d: mesh(Q, f, m)
    return Q
blade = ghost('blade', None, tuple(.25 + .6 * np.array(W['glow'])), 1.1)
bl = blade.node_tree.nodes; next(n for n in bl if n.type == 'EMISSION').inputs[0].default_value = (*W['glow'], 1)
if 'right' in W: item(W['right'], 1, blade)
if 'left' in W: item(W['left'], 2, blade)
if 'shoulder' in W: item('R' + W['shoulder'], 5, metal); item('L' + W['shoulder'], 6, metal)
if 'helm' in W: item(W['helm'], 11, metal)
# the eyes burn: found on the face of the resting body, moved with the head
EY = {'HumanMale': (1.835, .033), 'OrcMale': (2.165, .05), 'NightElfMale': (2.235, .036)}[W['body']]; F0 = np.concatenate([f for g, f in subs if g == 0]); near = lambda y, z: max((M.V[f].mean(0)[0] for f in F0 if abs(M.V[f].mean(0)[1] - y) < .03 and abs(M.V[f].mean(0)[2] - z) < .03), default=None)
hb = at[11][0]
for sd in (-1, 1):
    x = near(sd * EY[1], EY[0])
    if x is None: continue
    q = G[hb] @ np.array([x + .004, sd * EY[1], EY[0], 1.]); bpy.ops.mesh.primitive_uv_sphere_add(radius=.014 if W['body'] != 'OrcMale' else .019, location=q[:3]); bpy.context.object.data.materials.append(light_mat(tuple(.4 + .6 * np.array(W['glow'])), 6))
if W.get('wolf'):
    wm = m2anim.M2(m2x.find('DireWolf')); X = wm.pose(0, .3); _, ws, _ = parts(m2x.find('DireWolf')); X = X * .62; X = X + np.array([-.55, .95, 0]); wolf = ghost('wolf', None, (.45, .68, .95), bump=.5)
    for g, f in ws: mesh(X, f, wolf)
for o in list(bpy.context.collection.objects): o.location.z -= base
def lamp(pos, c, k, s=1.2):
    d = bpy.data.lights.new('l', 'AREA'); d.energy, d.size, d.color = k, s, c; o = bpy.data.objects.new('l', d); o.location = pos; o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o)
yaw = math.radians(W['yaw']); big = {'HumanMale': 1., 'OrcMale': 1.1, 'NightElfMale': 1.14}[W['body']]
def away(d, a, z): return (d * math.cos(a), d * math.sin(a), z)
lamp(away(3, yaw + .9, 3.2), (.75, .9, 1.), 80); lamp(away(3, yaw - 1.2, 1.2), (.3, .55, 1.), 45); lamp(away(2.6, yaw + math.pi, 2.6), (.4, .8, 1.), 90); lamp(away(1.6, yaw + .2, .15), W['glow'], 14, .6)
c = bpy.data.cameras.new('c'); c.lens = 63; co = bpy.data.objects.new('c', c); co.location = away(5.6 * big, yaw, 1.5); co.rotation_euler = (Vector((0, 0, 1.12 * big)) - Vector(co.location)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(co); S.camera = co
S.render.image_settings.color_mode = 'RGBA'; S.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('ok', NAME)
