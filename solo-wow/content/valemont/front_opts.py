"""Front-entrance door options, rendered in place: each door scaled to fill the 11 x 9.85 yd doorway on its tighter side,
the rest of the doorway closed with stone jambs / a deeper lintel, shown shut and open."""
import os, sys, math, numpy as np
src = open('/tmp/wmo/preview_manor.py').read().split('# ---------------- shots')[0].replace("for d in M.get('doors', []):", "for d in M.get('doors', [])[1:]:")
exec(src)
sys.path.insert(0, '/tmp/wmo'); import m2anim
from mathutils import Vector, Matrix
CQ = M['cq']; PLs = PL + 0.35; OW, OH = 11.0, 9.85; XC = -CQ - 0.5
OPTS = [('A', 'BlackRockIronDoor01', 2752, 'Blackrock iron double doors', 'dark iron, swing inward', (0.07, 0.065, 0.07), 0.9),
        ('B', 'BFD_BrassDoors', 460, 'Blackfathom brass double doors', 'bronze plates, swing inward', (0.42, 0.26, 0.09), 0.9),
        ('C', 'StormwindDoor', 4413, 'Stormwind wooden door', 'oak + iron bands, one big leaf swings in', None, 0.0),
        ('D', 'Stone_Door01', 4791, 'Maraudon stone slab door', 'two stone halves slide apart', (0.36, 0.33, 0.30), 0.0),
        ('E', 'HyjalGate', 4751, 'Hyjal gate', 'heavy wood & iron, two leaves swing', (0.26, 0.17, 0.10), 0.3),
        ('F', 'BlackRockDoors01', 2750, 'Blackrock double doors (narrow)', 'iron-banded, swing inward', (0.16, 0.12, 0.11), 0.6)]
JM = bpy.data.materials.new('jamb'); JM.use_nodes = True; JM.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.18, 0.23, 1)
TEXDIR = '/mnt/user-data/uploads/New folder/_download/extract/patch/'
def door_mat(key, col, metal, png):
    m = bpy.data.materials.new(key); m.use_nodes = True; pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Roughness'].default_value = 0.55 if metal else 0.8
    if png:
        im = m.node_tree.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(png); m.node_tree.links.new(im.outputs['Color'], pb.inputs['Base Color'])
    else: pb.inputs['Base Color'].default_value = (*col, 1); pb.inputs['Metallic'].default_value = metal
    return m
made = []
def clear():
    for o in made: bpy.data.objects.remove(o)
    made.clear()
def box(c, h, m):
    me = bpy.data.meshes.new('j'); v = [(c[0] + sx * h[0], c[1] + sy * h[1], c[2] + sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m)
    o = bpy.data.objects.new('j', me); scn.collection.objects.link(o); made.append(o)
def shot(path, loc, tgt, fov):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)
scn.render.resolution_x, scn.render.resolution_y = 960, 720
lo6 = bpy.data.objects.new('porch', bpy.data.lights.new('porch', 'POINT')); lo6.data.energy = 3500; lo6.location = (XC - 8, 0, PL + 9); scn.collection.objects.link(lo6)
info = {}
Lh = bpy.data.lights.new('hall', 'POINT'); Lh.energy = 9000; oh = bpy.data.objects.new('hall', Lh); oh.location = (0, 0, M['hall_floor'] + 9); scn.collection.objects.link(oh)
for tag, stem, did, name, desc, col, metal in OPTS:
    if os.environ.get('ONLY') and tag not in os.environ['ONLY']: continue
    clear(); A = np.load('/tmp/wmo/anim/%s.npz' % stem); F, UV, T = m2anim.mesh(stem)
    C = A['C']; u = C[np.unique(F)]; lo, hi = u.min(0), u.max(0); W, H = hi[1] - lo[1], hi[2] - lo[2]
    s = min(OW / W, OH / H); Wd, Hd = W * s, H * s
    yaw = math.pi if A['O'][np.unique(F)].min(0)[0] < lo[0] - 1 else 0.0          # swing into the hall, whichever way the model opens
    png = os.environ.get('DOORPNG') or None
    if col is None and not png:
        t = [x for x in T if x]; png = t[0] if t else None
        if png is None:
            for nm in ('MM_STRMWND_DOORS_01.BLP',):
                p = TEXDIR + 'DUNGEONS/TEXTURES/DOOR/' + nm
                if os.path.exists(p):
                    from PIL import Image; png = '/tmp/wmo/anim/sw_door.png'; Image.open(p).convert('RGBA').save(png)
    dm = door_mat(stem, col or (0.3, 0.2, 0.1), 0.0 if png else metal, png)
    for jx in (() if os.environ.get('NOJAMB') else (-1, 1)):                                    # jambs in the leftover width
        g = (OW - Wd) / 2
        if g > 0.02: box((XC + 0.1, jx * (Wd / 2 + g / 2), PL + 5.1), (1.0, g / 2, 5.1), JM)
    if OH - Hd > 0.02 and not os.environ.get('NOJAMB'): box((XC + 0.1, 0, PLs + Hd + (OH - Hd) / 2), (1.0, OW / 2, (OH - Hd) / 2), JM)
    info[tag] = (Wd, Hd, s)
    for state in ('C', 'O'):
        V = A[state]; me = bpy.data.meshes.new('door'); me.from_pydata(V.tolist(), [], F.tolist()); me.materials.append(dm)
        if png:
            uvl = me.uv_layers.new(); lv = np.array([l.vertex_index for l in me.loops]); uu = UV[lv].copy(); uu[:, 1] = 1 - uu[:, 1]; uvl.data.foreach_set('uv', uu.ravel())
        o = bpy.data.objects.new('door', me); scn.collection.objects.link(o)
        c0 = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
        o.matrix_world = Matrix.Translation((XC, 0, PLs)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(-c0)
        if state == 'C': shot('/tmp/wmo/fo_%s_C.png' % tag, (XC - 24, -2.5, PL + 5.5), (XC, 0, PL + 5.0), 50)
        else: shot('/tmp/wmo/fo_%s_O.png' % tag, (XC - 19, -9, PL + 5.5), (XC + 6, 1, PL + 4.5), 55)
        if os.environ.get('NOJAMB'):
            shot('/tmp/wmo/fo_%s_%sz.png' % (tag, state), (XC - 9, 7.5, PL + 3.0), (XC, 3.5, PL + 4.0), 60)        # close on a jamb
            shot('/tmp/wmo/fo_%s_%si.png' % (tag, state), (XC + 20, 3, PL + 5.0), (XC, 0, PL + 4.8), 60)          # from inside the hall
        bpy.data.objects.remove(o)
    print('OPTDONE', tag, 'door %.2f x %.2f  scale %.3f' % (Wd, Hd, s), flush=True)
import json; json.dump(info, open('/tmp/wmo/fo_info_%s.json' % os.environ.get('ONLY', 'all'), 'w'))
