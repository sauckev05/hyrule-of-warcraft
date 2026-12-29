"""The finished chest model (content/build_darkmoon_chest.py) in the same dark corner, and its OBJ and FBX for the user (trade models as OBJ/FBX).
render_model.py <model folder> <out.png> [samples] [scale%] [look]"""
import math, os, struct, sys
import numpy as np
D, LOOK = sys.argv[1], sys.argv[5] if len(sys.argv) > 5 else 'DarkmoonChest'; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0]] + sys.argv[2:5]
src = open(os.path.join(HERE, 'render_chest.py')).read().replace("H = os.path.dirname(os.path.abspath(__file__))", "H = HERE"); a, e = src.index('shell = shellmat()'), src.index('glow, pale ='); src = src[:a] + '#CHEST#\n' + src[e:]
def load(path):
    raw = open(path, 'rb').read(); keep = m2x.mpq.read_chain; m2x.mpq.read_chain = lambda *a: raw; h = m2anim.M2('x'); m2x.mpq.read_chain = keep; b = h.b; u = lambda o: struct.unpack_from('<II', b, o); n, o = u(0x44); v = struct.unpack_from('<11I', b, u(0x4C)[1])
    I = np.frombuffer(b, '<u2', v[0], v[1]); T = np.frombuffer(b, '<u2', v[2], v[3]); h.F = I[T].reshape(-1, 3); h.UV = np.array([struct.unpack_from('<2f', b, o + k * 48 + 32) for k in range(n)]); h.N = np.array([struct.unpack_from('<3f', b, o + k * 48 + 20) for k in range(n)]); h.part = np.zeros(len(h.F), int)
    for s in range(v[6]): q = struct.unpack_from('<10H', b, v[7] + s * 32); h.part[q[4] // 3:(q[4] + q[5]) // 3] = s
    return h
NEW = '''
goldm = mat((.86, .55, .15), .31, .9); black = mat((.02, .01, .04), .6)
MODEL = load(os.path.join(D, LOOK + '.m2')); TEX = os.path.join(D, LOOK + '.png'); skin, shine = mat((1, 1, 1), .75, image=TEX), mat((1., .86, .55), .4, emit=1.3)
def chest(clip, x, y, o):
    P = put(MODEL.pose(clip, .5), x, y, 0, o); ob = mesh(P, MODEL.F, [skin, shine], MODEL.part, MODEL.UV); ob.data.materials[0].use_backface_culling = True
    return lambda V: put(np.asarray(V, float), x, y, 0, o)
'''
src = src.replace('#CHEST#', NEW); src = '\n'.join(l for l in src.split('\n') if not l.startswith('crest(') and 'crest(opened' not in l and not l.startswith('up = np.array'))
src = src.replace("; crest(opened, mid, (0, 1, 0), up, .17, pale)", ''); exec(src)
# ---- OBJ (closed, open) and an FBX whose lid opens
def obj(name, clip):
    P = MODEL.pose(clip, .5)[:, [1, 2, 0]] * (1, 1, 1); L = ['mtllib %s.mtl' % LOOK]; L += ['v %.5f %.5f %.5f' % tuple(p) for p in P] + ['vt %.5f %.5f' % (s, 1 - t) for s, t in MODEL.UV]
    for g, k in (('chest', 0), ('moon', 1)): L += ['g ' + g, 'usemtl ' + g] + ['f ' + ' '.join('%d/%d' % (c + 1, c + 1) for c in f) for f in MODEL.F[MODEL.part == k]]
    open(os.path.join(D, name), 'w').write('\n'.join(L) + '\n')
obj(LOOK + '_closed.obj', 147); obj(LOOK + '_open.obj', 149); open(os.path.join(D, LOOK + '.mtl'), 'w').write(''.join('newmtl %s\nKd 1 1 1\n%smap_Kd %s.png\n' % (g, 'Ke 1 .85 .55\n' if g == 'moon' else '', LOOK) for g in ('chest', 'moon')))
for q in list(bpy.data.objects): bpy.data.objects.remove(q)
for n in range(2): S.frame_start, S.frame_end = 1, 21
S.render.fps = 30; piv = Vector(MODEL.bones[5][2]); isl = MODEL.I[:, 0] == 5; par = []
for nm, k in (('Chest', ~isl[MODEL.F[:, 0]]), ('Lid', isl[MODEL.F[:, 0]])):
    used = np.unique(MODEL.F[k]); r = np.zeros(len(MODEL.V), int); r[used] = np.arange(len(used)); base = np.array(piv) if nm == 'Lid' else np.zeros(3); o = mesh(MODEL.V[used] - base, r[MODEL.F[k]], [skin, shine], MODEL.part[k], MODEL.UV[used]); o.name = nm; o.location = piv if nm == 'Lid' else (0, 0, 0); par.append(o)
lidob = par[1]; lidob.parent = par[0]; ai = [i for i, a in enumerate(MODEL.anims) if a[0] == 148][0]; an = MODEL.anims[ai]; lidob.rotation_mode = 'QUATERNION'; from mathutils import Matrix
for k in range(21):
    tm = an[2] + (an[3] - an[2]) * k / 20; tr = MODEL.bones[5][1]; lidob.rotation_quaternion = Matrix(m2anim.qmat(MODEL.val(tr[1], ai, tm, 16, '<4f', np.array([0, 0, 0, 1.]))).tolist()).to_quaternion(); lidob.location = piv + Vector(MODEL.val(tr[0], ai, tm, 12, '<3f', np.zeros(3)))
    lidob.keyframe_insert('rotation_quaternion', frame=k + 1); lidob.keyframe_insert('location', frame=k + 1)
bpy.ops.export_scene.fbx(filepath=os.path.join(D, LOOK + '.fbx'), use_selection=False, path_mode='COPY', embed_textures=True, bake_anim=True, object_types={'MESH'}); print('lid opens to', [round(x, 2) for x in lidob.rotation_quaternion])
