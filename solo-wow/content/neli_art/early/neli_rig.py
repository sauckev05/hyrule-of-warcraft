# Neli's rig and animation player.
# Builds one of her looks (day / night) in Blender exactly as the stills do, then rigs it the way the game will:
# the HumanFemaleKid skeleton (52 bones) plus new bones (eyes, blink, pendant, lantern), skin weights for every
# vertex, and the M2 bone tracks (pivot, translation, rotation, scale; parent before child). Frames are posed on
# the CPU (linear blend skinning, up to 4 bones a vertex) so the preview moves the way the M2 will in the game.
import os, sys, math, struct
import numpy as np
LOOK = os.environ.get('LOOK', 'day')
os.environ.setdefault('VIEWS', '0'); os.environ.setdefault('EYES', 'move'); os.environ.setdefault('BLINK', '1')
sys.path.insert(0, '/home/claude/body'); sys.path.insert(0, '/home/claude/neli')
import bpy, bmesh, mathutils
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.kdtree import KDTree

# ---------- 1. build her, exactly as the stills ----------
_src = open('/home/claude/neli/render_%s.py' % LOOK).read()
_argv = sys.argv; sys.argv = ['neli', '--', '/tmp/unused.png']
NS = {'__name__': 'neli_scene'}
exec(compile(_src[:_src.index('scn = bpy.context.scene')], 'render_%s.py' % LOOK, 'exec'), NS)
sys.argv = _argv
k, f, kpos, T, fam, wsum = NS['k'], NS['f'], NS['kpos'], NS['T'], NS['fam'], NS['wsum']
OB = bpy.data.objects['n']; ME = OB.data
RIM = bpy.data.objects.get('eye_rim'); IRIS = bpy.data.objects.get('irises'); LIDS = bpy.data.objects.get('lids')
CANDLE = bpy.data.objects.get('candle')

# ---------- 2. bones ----------
KIDB = [dict(parent=b['parent'], pivot=Vector(b['pivot'])) for b in k.bones]
HEAD, JAW, NECK, PELVIS, HAND_R = 21, 28, 16, 12, 46
import eyes_move, eyelid
EYE_DEPTH = float(os.environ.get('EYE_DEPTH', '0.020'))       # the eyeball's centre, this far behind the eye (fits the face's curve)
def _surface_x(y, z):
    from mathutils.bvhtree import BVHTree
    skin = [list(p.vertices) for p in ME.polygons if p.material_index == 3]
    bv = BVHTree.FromPolygons([v.co for v in ME.vertices], skin)
    h = bv.ray_cast(Vector((0.4, y, z)), Vector((-1, 0, 0)))
    return h[0].x if h[0] is not None else 0.08
NEW = {}
def add_bone(name, parent, pivot):
    NEW[name] = len(KIDB); KIDB.append(dict(parent=parent, pivot=Vector(pivot))); return NEW[name]
for s, nm in ((1, 'eye_l'), (-1, 'eye_r')):
    ey, ez = s * eyes_move.EYE_Y, eyes_move.EYE_Z - 0.0002
    add_bone(nm, HEAD, (_surface_x(ey, ez) - EYE_DEPTH, ey, ez))
add_bone('blink', HEAD, (0.0, 0.0, eyelid.EYE_Z + eyelid.AT))         # the lids close downward from their top edge
add_bone('pendant', NECK, (0.0, 0.0, 0.0))                             # pivot set below, at the crescent's loop
add_bone('lantern', HAND_R, (-0.02, -0.212, 0.491))                   # where the bail ring passes through her fingers
NB = len(KIDB)
CHILDREN_ORDER = []
_seen = set()
def _order(i):
    if i in _seen: return
    p = KIDB[i]['parent']
    if p >= 0: _order(p)
    _seen.add(i); CHILDREN_ORDER.append(i)
for i in range(NB): _order(i)

# ---------- 3. skin weights ----------
V = np.array([v.co[:] for v in ME.vertices]); NV = len(V)
vmat = np.full(NV, -1)
for p in ME.polygons:
    for vi in p.vertices: vmat[vi] = max(vmat[vi], p.material_index) if p.material_index != 3 else (vmat[vi] if vmat[vi] >= 0 else 3)
def kd_from(points):
    t = KDTree(len(points))
    for i, p in enumerate(points): t.insert(p, i)
    t.balance(); return t
KSRC = [tuple(p) for p in kpos]; KW = [dict((b, w / 255.0) for w, b in zip(v['w'], v['bi']) if w) for v in k.verts]
kkd = kd_from(KSRC)
HEADF, JAWF = fam(f, 63), fam(f, 76)
FSRC, FW = [], []
for v in f.verts:                                                   # her head comes from the adult head: its weights, mapped to the kid's head and jaw
    if wsum(v, HEADF) < 0.5: continue
    FSRC.append(T(v['pos'], v)); FW.append({JAW: 1.0} if wsum(v, JAWF) >= 0.5 else {HEAD: 1.0})
fkd = kd_from(FSRC)
def near(kd, W, p, n=4):
    out = {}; hits = kd.find_n(p, n); tot = 0.0
    for co, i, d in hits:
        w = 1.0 / (d + 1e-4); tot += w
        for b, x in W[i].items(): out[b] = out.get(b, 0.0) + x * w
    return {b: x / tot for b, x in out.items()}
def mix(a, b, t):
    out = {x: y * (1 - t) for x, y in a.items()}
    for x, y in b.items(): out[x] = out.get(x, 0.0) + y * t
    return out
def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
CHOKER_I = NS.get('CHOKER_I'); EAR_I = NS.get('EAR_I'); LANT = NS.get('LANT')
SKIRT = {5, 6, 7, 8, 10}
LPOS = NS.get('LPOS') if 'LPOS' in NS else None
_lant_c = Vector((-0.02, -0.212, 0.44))
W = []
pend_pts = []
for i, p in enumerate(V):
    x, y, z = p; m = vmat[i]; base = near(kkd, KW, p)
    if LANT is not None and (LANT <= m <= LANT + 3 or (m == 11 and (Vector(p) - _lant_c).length < 0.075)):
        w = {NEW['lantern']: 1.0}
    elif m == 11 and 0.88 < z < 0.96 and x > 0.02 and abs(y) < 0.03:      # the crescent and its loop
        w = {NEW['pendant']: 1.0}; pend_pts.append(p)
    elif CHOKER_I is not None and m in (CHOKER_I, 11) and z > 0.9 and abs(y) < 0.1:
        w = {NECK: 1.0}
    elif EAR_I is not None and m == EAR_I:
        w = {HEAD: 1.0}
    elif m == 4:                                                    # hair: on the head above, settling onto the back and shoulders below
        hb = ss(0.90, 0.99, z); w = mix(base, {HEAD: 1.0}, hb)
    elif z > 0.925 and abs(y) < 0.095 and x > -0.13 and m in (3, 4, -1):
        hb = ss(0.93, 0.965, z); w = mix(base, near(fkd, FW, p, 3), hb)
    elif m in SKIRT and z < 0.745:                                   # the bell skirt sways with her hips, a little with her legs
        w = mix(base, {PELVIS: 1.0}, 0.6)
    else:
        w = base
    top = sorted(w.items(), key=lambda q: -q[1])[:4]; s_ = sum(q[1] for q in top) or 1.0
    W.append([(b, q / s_) for b, q in top])
if pend_pts:
    pp = np.array(pend_pts); KIDB[NEW['pendant']]['pivot'] = Vector((pp[:, 0].mean(), 0.0, pp[:, 2].max()))
BI = np.zeros((NV, 4), int); BW = np.zeros((NV, 4))
for i, ws in enumerate(W):
    for j, (b, q) in enumerate(ws): BI[i, j] = b; BW[i, j] = q

# ---------- 4. materials keep their painting where it was at rest ----------
def add_rest(me):
    co = np.array([v.co[:] for v in me.vertices], dtype=np.float32)
    a = me.attributes.get('rest_co') or me.attributes.new('rest_co', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', co.ravel())
    cn = np.array([n.vector[:] for n in me.corner_normals], dtype=np.float32)
    b = me.attributes.get('rest_no') or me.attributes.new('rest_no', 'FLOAT_VECTOR', 'CORNER'); b.data.foreach_set('vector', cn.ravel())
for o in (OB, RIM, IRIS, LIDS):
    if o is not None: add_rest(o.data)
for mt in bpy.data.materials:
    if not mt.use_nodes: continue
    nt = mt.node_tree
    for node in list(nt.nodes):
        if node.type == 'TEX_COORD':
            for l in list(node.outputs['Object'].links):
                at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest_co'; at.attribute_type = 'GEOMETRY'
                nt.links.new(at.outputs['Vector'], l.to_socket)
        if node.type == 'VECT_TRANSFORM' and node.vector_type == 'NORMAL':
            for l in list(node.outputs[0].links):
                at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest_no'; at.attribute_type = 'GEOMETRY'
                nt.links.new(at.outputs['Vector'], l.to_socket)

# the two irises as separate pieces, each on its own eye bone
IRIS_L = IRIS_R = None
if IRIS is not None:
    def split(side):
        o = IRIS.copy(); o.data = IRIS.data.copy(); bpy.context.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y * side < 0], context='VERTS')
        bm.to_mesh(o.data); bm.free(); return o
    IRIS_L, IRIS_R = split(1), split(-1); bpy.data.objects.remove(IRIS)

# ---------- 5. M2 bone tracks ----------
def load_tracks(path):
    d = open(path, 'rb').read()
    na, oa = struct.unpack_from('<2I', d, 0x1c)
    anims = [struct.unpack_from('<2H2I', d, oa + i * 68) for i in range(na)]
    nb, ob = struct.unpack_from('<2I', d, 0x34)
    tracks = []
    for i in range(nb):
        o = ob + i * 108; tr = []
        for off, size in ((12, 3), (40, 4), (68, 3)):
            it, gs, nr, orr, nt, ot, nv, ov = struct.unpack_from('<hh6I', d, o + off)
            rng = [struct.unpack_from('<2I', d, orr + j * 8) for j in range(nr)]
            tm = list(struct.unpack_from('<%dI' % nt, d, ot)) if nt else []
            vals = [struct.unpack_from('<%df' % size, d, ov + j * size * 4) for j in range(nv)]
            tr.append(dict(rng=rng, t=tm, v=vals))
        tracks.append(tr)
    return anims, tracks
ANIMS, TRACKS = load_tracks('/home/claude/neli/HumanFemaleKid.m2')
def _sample(tr, ai, t, kind):
    if not tr['t']: return None
    if tr['rng'] and ai < len(tr['rng']):
        a, b = tr['rng'][ai]
    else:
        a, b = 0, len(tr['t']) - 1
    if b < a or a >= len(tr['t']): return None
    b = min(b, len(tr['t']) - 1)
    ts = tr['t']
    if t <= ts[a] or a == b: v = tr['v'][a]; return v
    if t >= ts[b]: return tr['v'][b]
    for j in range(a, b):
        if ts[j] <= t <= ts[j + 1]:
            u = (t - ts[j]) / max(1, ts[j + 1] - ts[j]); v0, v1 = tr['v'][j], tr['v'][j + 1]
            if kind == 'r':
                q0 = Quaternion((v0[3], v0[0], v0[1], v0[2])); q1 = Quaternion((v1[3], v1[0], v1[1], v1[2]))
                q = q0.slerp(q1, u); return (q.x, q.y, q.z, q.w)
            return tuple(p + (q - p) * u for p, q in zip(v0, v1))
    return tr['v'][a]
def anim_index(aid, sub=0):
    n = 0
    for i, a in enumerate(ANIMS):
        if a[0] == aid:
            if n == sub: return i
            n += 1
    return None
def base_pose(ai, ms):
    """local (trans, quat, scale) of every kid bone at ms into animation ai (looping)"""
    aid, sub, s, e = ANIMS[ai]; t = s + (ms % max(1, e - s))
    out = {}
    for i, tr in enumerate(TRACKS):
        tt = _sample(tr[0], ai, t, 't'); rr = _sample(tr[1], ai, t, 'r'); sc = _sample(tr[2], ai, t, 's')
        q = Quaternion((rr[3], rr[0], rr[1], rr[2])) if rr else Quaternion()
        if os.environ.get('QCONJ') == '1': q = q.conjugated()
        out[i] = (Vector(tt) if tt else Vector(), q, Vector(sc) if sc else Vector((1, 1, 1)))
    return out

# ---------- 6. posing ----------
def euler_q(r): return Euler([math.radians(a) for a in r], 'XYZ').to_quaternion()
def pose_matrices(local):
    """local: bone -> (t, q, s); extra bones default to rest. Returns world matrices (pivot-centred, M2 style)."""
    G = [None] * NB
    for i in CHILDREN_ORDER:
        p = KIDB[i]['pivot']; t, q, s = local.get(i, (Vector(), Quaternion(), Vector((1, 1, 1))))
        M = Matrix.Translation(p + t) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1.0)) @ Matrix.Translation(-p)
        par = KIDB[i]['parent']
        G[i] = (G[par] @ M) if par >= 0 else M
    return G
REST_V = V.copy()
REST_WORLD = {o.name: o.matrix_world.copy() for o in (RIM, IRIS_L, IRIS_R, LIDS, CANDLE) if o is not None}
def apply_pose(G, blink=0.0):
    mats = np.array([np.array(g) for g in G])                       # NB x 4 x 4
    hv = np.c_[REST_V, np.ones(NV)]
    out = np.zeros((NV, 3))
    for j in range(4):
        Mj = mats[BI[:, j]]                                         # NV x 4 x 4
        out += BW[:, j:j + 1] * np.einsum('nij,nj->ni', Mj, hv)[:, :3]
    ME.vertices.foreach_set('co', out.astype(np.float32).ravel()); ME.update()
    if RIM: RIM.matrix_world = G[HEAD] @ REST_WORLD[RIM.name]
    if IRIS_L: IRIS_L.matrix_world = G[NEW['eye_l']] @ REST_WORLD[IRIS_L.name]
    if IRIS_R: IRIS_R.matrix_world = G[NEW['eye_r']] @ REST_WORLD[IRIS_R.name]
    if LIDS:
        LIDS.hide_render = blink < 0.08
        LIDS.matrix_world = G[NEW['blink']] @ REST_WORLD[LIDS.name]
    if CANDLE: CANDLE.matrix_world = G[NEW['lantern']] @ REST_WORLD[CANDLE.name]

def eye_local(dy, dz):
    """the eye bones turn about the eyeball's centre so the iris slides across the eye by (dy, dz)"""
    q = Euler((0.0, -dz / EYE_DEPTH, dy / EYE_DEPTH), 'XYZ').to_quaternion()
    return (Vector(), q, Vector((1, 1, 1)))
def blink_local(b):
    """b 0 = open (lids folded up out of sight), 1 = closed"""
    return (Vector(), Quaternion(), Vector((1.0, 1.0, max(0.02, b))))

def pose(base_ai=None, base_ms=0.0, extra=None, look=(0.0, 0.0), blink=0.0, extra_t=None):
    """extra: bone -> (rx, ry, rz) degrees, turned in the parent's frame after the base animation;
    extra_t: bone -> (dx, dy, dz) metres"""
    local = base_pose(base_ai, base_ms) if base_ai is not None else {}
    for b, r in (extra or {}).items():
        t, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
        local[b] = (t, euler_q(r) @ q, s)
    for b, d in (extra_t or {}).items():
        t, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
        local[b] = (t + Vector(d), q, s)
    local[NEW['eye_l']] = eye_local(*look); local[NEW['eye_r']] = eye_local(*look)
    local[NEW['blink']] = blink_local(blink)
    G = pose_matrices(local); apply_pose(G, blink); return G

# ---------- 7. scene ----------
def setup_scene(res=(540, 720), cam=((2.2, -1.5, 0.75), 0.75, 1.3), samples=10, engine='CYCLES'):
    scn = bpy.context.scene
    scn.render.engine = engine
    if engine == 'CYCLES':
        scn.cycles.samples = samples; scn.cycles.device = 'CPU'; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.world = bpy.data.worlds.new('w'); scn.world.use_nodes = True
    scn.world.node_tree.nodes['Background'].inputs[0].default_value = (0.16, 0.17, 0.19, 1)
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = cam[2]
    co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co); scn.camera = co
    co.location = cam[0]
    tg = bpy.data.objects.new('ct', None); tg.location = (0, 0, cam[1]); bpy.context.collection.objects.link(tg)
    cc = co.constraints.new('TRACK_TO'); cc.target = tg; cc.track_axis = 'TRACK_NEGATIVE_Z'; cc.up_axis = 'UP_Y'
    for n, loc, e in (('k', (4, -2, 3), 300), ('f', (3, 3, 1.5), 120), ('r', (-3, 0, 2), 150)):
        l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = 3
        lo = bpy.data.objects.new(n, l); lo.location = loc; bpy.context.collection.objects.link(lo)
        t2 = bpy.data.objects.new('t' + n, None); t2.location = (0, 0, 0.6); bpy.context.collection.objects.link(t2)
        c2 = lo.constraints.new('TRACK_TO'); c2.target = t2; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
    return scn
def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
