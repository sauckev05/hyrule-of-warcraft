# Pose and draw the model exactly as the game client parsed it (the dump from benilla's neli_check example):
# its own skeleton, keys, skin, textures and per-batch alpha. GP_DUMP, GP_SHOTS="seq:time,...", GP_OUT
import bpy, os, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
DUMP = os.environ.get('GP_DUMP', '/tmp/neli_check.txt'); TEXDIR = os.environ.get('GP_TEX', '/tmp/neli_tex')
bones, subs, seqs = [], [], []
cur = None; cseq = None
for ln in open(DUMP):
    p = ln.split()
    if not p: continue
    if p[0] == 'B': bones.append(dict(parent=int(p[2]), pivot=Vector(map(float, p[3:6]))))
    elif p[0] == 'S':
        tex = ln.split('Some("')[1].split('")')[0].split('\\\\')[-1] if 'Some(' in ln else None
        rest = ln.split(')', 1)[1].split() if 'Some(' in ln else p[3:]
        cur = dict(tex=tex, blend=rest[0], two=rest[1] == 'true', V=[], I=[], A={}); subs.append(cur)
    elif p[0] == 'V': cur['V'].append([float(x) for x in p[1:]])
    elif p[0] == 'I': cur['I'] = [int(x) for x in p[1:]]
    elif p[0] == 'A': subs[int(p[1])]['A'][int(p[2])] = [float(x) for x in p[3:]]
    elif p[0] == 'Q': cseq = dict(aid=int(p[2]), dur=float(p[4]), T={}, R={}, C={}); seqs.append(cseq)
    elif p[0] in 'TRC':
        keys = []
        for kv in p[2:]:
            t, v = kv.split(':'); keys.append((float(t), [float(x) for x in v.split(',')]))
        cseq[p[0]][int(p[1])] = keys
def samp(keys, t, d):
    if not keys: return d
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            if len(a) == 4:
                a_ = np.array(a); b_ = np.array(b)
                if a_.dot(b_) < 0: b_ = -b_
                q = a_ + (b_ - a_) * u; return list(q / np.linalg.norm(q))
            return [x + (y - x) * u for x, y in zip(a, b)]
    return keys[-1][1]
def pose(si, t):
    s = seqs[si]; G = []
    for i, b in enumerate(bones):
        tt = Vector(samp(s['T'].get(i), t, [0, 0, 0])); r = samp(s['R'].get(i), t, [0, 0, 0, 1]); sc = samp(s['C'].get(i), t, [1, 1, 1])
        q = Quaternion((r[3], r[0], r[1], r[2])); p = b['pivot']
        M = Matrix.Translation(p + tt) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1)) @ Matrix.Translation(-p)
        G.append(G[b['parent']] @ M if b['parent'] >= 0 else M)
    return np.array([np.array(g) for g in G])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
mats = {}
def mat(tex, blend):
    k = (tex, blend)
    if k in mats: return mats[k]
    m = bpy.data.materials.new(tex + blend); m.use_nodes = True; nt = m.node_tree; pb = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEXDIR + '/' + tex.replace('.blp', '') + '.png'); im.interpolation = 'Linear'
    nt.links.new(im.outputs['Color'], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.8
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.name = 'alpha'; a.inputs[1].default_value = 1.0
    if blend == 'AlphaTest':
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 224 / 255 - 1e-4   # the game's alpha-key reference
        nt.links.new(im.outputs['Alpha'], g.inputs[0]); nt.links.new(g.outputs[0], a.inputs[0])
    elif blend == 'Blend': nt.links.new(im.outputs['Alpha'], a.inputs[0])
    else: a.inputs[0].default_value = 1.0
    nt.links.new(a.outputs[0], pb.inputs['Alpha'])
    if os.environ.get('GP_FLAT'):                         # texture only, no light: to tell paint from shading
        nt.links.new(im.outputs['Color'], pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value = 1.0; pb.inputs['Base Color'].default_value = (0, 0, 0, 1)
        for l_ in list(nt.links):
            if l_.to_socket == pb.inputs['Base Color']: nt.links.remove(l_)
    if 'Glow' in tex:                                     # the lantern's light pages draw unlit (emission) in the game
        nt.links.new(im.outputs['Color'], pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value = 1.0
    mats[k] = m; return m
OBS = []
for k, s in enumerate(subs):
    V = np.array(s['V']); me = bpy.data.meshes.new('s%d' % k)
    I = np.array(s['I']).reshape(-1, 3); me.from_pydata(V[:, :3].tolist(), [], I.tolist())
    uv = me.uv_layers.new(); lv = np.array([l.vertex_index for l in me.loops]); uvs = V[lv, 3:5].copy(); uvs[:, 1] = 1 - uvs[:, 1]
    uv.data.foreach_set('uv', uvs.ravel())
    for pl in me.polygons: pl.use_smooth = True
    m = mat(s['tex'], s['blend']).copy(); me.materials.append(m)
    o = bpy.data.objects.new('s%d' % k, me); bpy.context.collection.objects.link(o)
    OBS.append((o, V, m))
if os.environ.get('GP_BED'):
    import struct as _st
    _b = open(os.environ['GP_BED'], 'rb').read(); _u = lambda o: _st.unpack_from('<I', _b, o)[0]
    _P = np.array([_st.unpack_from('<3f', _b, _u(0x48) + i * 48) for i in range(_u(0x44))])
    _vo = _u(0x50); _ni, _oi = _st.unpack_from('<II', _b, _vo); _nt, _ot = _st.unpack_from('<II', _b, _vo + 8)
    _idx = _st.unpack_from('<%dH' % _ni, _b, _oi); _tri = _st.unpack_from('<%dH' % _nt, _b, _ot)
    _F = [[_idx[_tri[i]], _idx[_tri[i + 1]], _idx[_tri[i + 2]]] for i in range(0, _nt, 3)]
    _c, _s_ = math.cos(-math.pi / 2), math.sin(-math.pi / 2); _k = float(os.environ.get('GP_BEDSCALE', '0.4'))
    _Q = np.c_[(_P[:, 0] * _c - _P[:, 1] * _s_) * _k, (_P[:, 0] * _s_ + _P[:, 1] * _c) * _k, _P[:, 2] * _k]
    _me = bpy.data.meshes.new('bed'); _me.from_pydata(_Q.tolist(), [], _F); _bo = bpy.data.objects.new('bed', _me); bpy.context.collection.objects.link(_bo)
    _bm = bpy.data.materials.new('bedm'); _bm.use_nodes = True; _bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.5, 0.35, 0.25, 1); _me.materials.append(_bm)
def place(si, t):
    G = pose(si, t)
    for k, (o, V, m) in enumerate(OBS):
        J = V[:, 5:9].astype(int); W = V[:, 9:13]; hv = np.c_[V[:, :3], np.ones(len(V))]; out = np.zeros((len(V), 3))
        for j in range(4): out += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
        o.data.vertices.foreach_set('co', out.ravel()); o.data.update()
        if V.shape[1] >= 16:                                 # the file's own normals, turned by the same bones (what the game lights)
            vn = np.zeros((len(V), 3)); hn = V[:, 13:16]
            for j in range(4): vn += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]][:, :3, :3], hn)
        else:                                                # old dumps: smooth normals welded across the UV seams
            F = np.array(subs[k]['I']).reshape(-1, 3)
            fn = np.cross(out[F[:, 1]] - out[F[:, 0]], out[F[:, 2]] - out[F[:, 0]])
            key = np.round(out / 1e-5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
            acc = np.zeros((inv.max() + 1, 3))
            for j in range(3): np.add.at(acc, inv[F[:, j]], fn)
            vn = acc[inv]
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        try: o.data.normals_split_custom_set_from_vertices(vn.tolist())
        except Exception: pass
        A = subs[k]['A'].get(si)
        al = 1.0 if A is None else A[int(round(t / max(1e-6, seqs[si]['dur']) * 20))]
        o.hide_render = al <= 0.0 or str(k) in os.environ.get('GP_HIDE', '').split(','); m.node_tree.nodes['alpha'].inputs[1].default_value = min(1.0, al)
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = int(os.environ.get('GP_SAMPLES', '8')); scn.cycles.device = 'CPU'
RX, RY = int(os.environ.get('GP_RX', '360')), int(os.environ.get('GP_RY', '420')); scn.render.resolution_x, scn.render.resolution_y = RX, RY; scn.render.film_transparent = False
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.65, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3; sun.data.use_shadow = False; sun.rotation_euler = (0.7, 0.2, 0.9); scn.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; scn.collection.objects.link(cam); scn.camera = cam
def shoot(path, loc=(2.4, -1.6, 0.75), tgt=(0, 0, 0.62), ortho=1.45):
    cam.location = loc; cam.data.ortho_scale = ortho
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); scn.render.filepath = path; bpy.ops.render.render(write_still=True)
from PIL import Image
shots = [x.split(':') for x in os.environ.get('GP_SHOTS', '0:1.0').split(',')]
ims = []
for i, (a, t) in enumerate(shots):
    si = next(j for j, s in enumerate(seqs) if s['aid'] == int(a)); place(si, float(t))
    view = os.environ.get('GP_VIEW', 'front')
    loc = {'front': (2.4, -1.6, 0.75), 'side': (0.2, -2.6, 0.8), 'face': (2.0, -1.2, 1.05), 'bed': (2.2, -2.6, 1.6)}[view]
    tgt = (0, 0, 0.95) if view == 'face' else ((0, 0, 0.4) if view == 'bed' else (0, 0, 0.62)); orth = 0.5 if view == 'face' else (2.8 if view == 'bed' else 1.45)
    if os.environ.get('GP_FACECAM'):                     # aim straight at her eyes, wherever her head has turned
        fo = [(o, V) for (o, V, m), s_ in zip(OBS, subs) if s_['blend'] == 'Opaque' and 'Face' in (s_['tex'] or '')][0]
        V0 = fo[1][:, :3]; near_ = np.linalg.norm(V0 - np.array([0.09, 0.0, 1.04]), axis=1) < 0.035      # her eyes' part of the face, at rest
        Pw = np.array([v.co[:] for v in fo[0].data.vertices]); P_ = Pw[near_]; c_ = P_.mean(0)
        _, _, vt = np.linalg.svd(P_ - c_); n_ = vt[2]
        if np.dot(n_, c_ - Pw.mean(0)) < 0: n_ = -n_                                                  # outward, away from her head
        yaw = float(os.environ.get('GP_FACEYAW', '0')); import math as _m
        R_ = np.array([[_m.cos(yaw), -_m.sin(yaw), 0], [_m.sin(yaw), _m.cos(yaw), 0], [0, 0, 1]]); n_ = R_ @ n_
        tgt = tuple(c_ - np.array([0, 0, float(os.environ.get('GP_FACEDZ', '0'))])); loc = tuple(np.array(tgt) + n_ * 2.0)
    if os.environ.get('GP_TGT'): tgt = tuple(map(float, os.environ['GP_TGT'].split(',')))
    if os.environ.get('GP_LOC'): loc = tuple(map(float, os.environ['GP_LOC'].split(',')))
    if os.environ.get('GP_ORTHO'): orth = float(os.environ['GP_ORTHO'])
    p = '/tmp/gp_%d.png' % i; shoot(p, loc, tgt, orth); ims.append(Image.open(p).convert('RGB'))
sheet = Image.new('RGB', (RX * len(ims), RY)); [sheet.paste(im, (i * RX, 0)) for i, im in enumerate(ims)]
sheet.save(os.environ.get('GP_OUT', '/tmp/game_preview.png')); print('PREVIEW DONE')
