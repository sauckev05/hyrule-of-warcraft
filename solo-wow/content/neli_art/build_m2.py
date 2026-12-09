# Stage 2: write Neli as a vanilla (v256) M2 with every solo animation, plus her BLP textures.
# LOOK=day|court|sneak|night  ->  export/game/Creature/Neli/Neli<Look>.m2 and its .blp pages
import os, sys, struct, math, time, io
LOOK = os.environ.get('LOOK', 'day'); os.environ['LOOK'] = LOOK
exec(open('/home/claude/neli/plush_play.py').read().split("if os.environ.get('PP_STILLS')")[0])
import numpy as np
from PIL import Image
FPS = float(os.environ.get('M2FPS', '15'))
BED_H = float(os.environ.get('BED_H', '0.546'))         # her mattress top above the ground she stands on (yards)
exec(open('/home/claude/neli/bed_climb.py').read())
exec(open('/home/claude/neli/neli_skin.py').read())       # reskin(): her mother's skin tone and grain on her face and dress pages     # CLIMB: into bed from its side; BED_X: how far behind her she lies
EXP = '/home/claude/neli/export'; GAME = EXP + '/game'; os.makedirs(GAME + '/Creature/Neli', exist_ok=True)
CAP = LOOK.capitalize(); MPQDIR = 'Creature\\Neli\\'
T0 = time.time()

# ---------------- capture hooks: the final bone locals of each frame, and the face/prop state ----------------
_CAP = {}
_pm = pose_matrices
def pose_matrices(local):
    G = _pm(local); _CAP['local'] = local; _CAP['G'] = G; return G
def apply_pose(G, blink=0.0, low=0.0):
    _CAP.update(blink=blink, low=low, props=dict(PROPS), eye=dict(EYE_STATE), brow=dict(BROW_STATE), Gf=G)

# ---------------- bones: topological order, then the export-only helpers ----------------
ORDER = list(CHILDREN_ORDER)
assert sorted(ORDER) == list(range(NB)), 'children order must cover every bone'
OLD2 = {o: i for i, o in enumerate(ORDER)}
BONES = [dict(old=o, parent=(OLD2[KIDB[o]['parent']] if KIDB[o]['parent'] >= 0 else -1), pivot=Vector(KIDB[o]['pivot'])) for o in ORDER]
for i, b in enumerate(BONES): assert b['parent'] < i
def xbone(name, parent_old, pivot):
    BONES.append(dict(old=None, name=name, parent=(OLD2[parent_old] if parent_old is not None else -1), pivot=Vector(pivot))); return len(BONES) - 1
# the pieces drawn over the face: where they sit at rest (in model space)
RW = lambda o: REST_WORLD[o.name] if o is not None and o.name in REST_WORLD else Matrix()
IRIS_OBJ = {'eye_l': IRIS_L, 'eye_r': IRIS_R}
XB = {}
for nm in ('eye_l', 'eye_r'):
    if IRIS_OBJ[nm] is not None: XB['iris_' + nm[-1]] = xbone('iris_' + nm[-1], HEAD, RW(IRIS_OBJ[nm]) @ EYE_C[nm])
BROW_C = {}
for nm, o in BROW.items():
    sd = 1 if nm == 'brow_l' else -1; R0 = BROW_REST[nm]
    BROW_C[nm] = Vector((float(R0[:, 0].mean()), sd * 0.0318, 1.0680))
    XB[nm] = xbone(nm, HEAD, RW(o) @ BROW_C[nm])
PLUSH_REST = Vector((0.25, 0.0, 0.80))
XB['plush'] = xbone('plush', clips.CHEST, PLUSH_REST)
XB['props'] = xbone('props', None, (0.0, 0.0, 0.0))
# pieces that show only in some moments (closed lids, the squint, the half-closed lids, a held sweet or coins, the chair,
# the wall) are switched by their own bone's scale: 1 shown, 0 folded away into a point inside her head or hand. Bones play
# with whatever animation the game runs, overlays included, so the eyelids can't miss an emote's eye state.
def xbone_n(name, parent_new, pivot):
    BONES.append(dict(old=None, name=name, parent=parent_new, pivot=Vector(pivot))); return len(BONES) - 1
_EW = {nm: RW(IRIS_OBJ[nm]) @ EYE_C[nm] for nm in ('eye_l', 'eye_r') if IRIS_OBJ[nm] is not None}
HEADC = sum(_EW.values(), Vector()) / max(1, len(_EW)) - Vector((0.05, 0.0, 0.0))     # inside her head, behind the eyes
XB['vis_rim'] = xbone('vis_rim', HEAD, HEADC); XB['vis_lids'] = xbone('vis_lids', NEW['blink'], HEADC); XB['vis_half'] = xbone('vis_half', HEAD, HEADC); XB['vis_low'] = xbone('vis_low', HEAD, HEADC)
XB['vis_coins'] = xbone('vis_coins', HAND_R, KIDB[HAND_R]['pivot']); XB['vis_candy'] = xbone('vis_candy', HAND_R, KIDB[HAND_R]['pivot'])
XB['vis_chair'] = xbone_n('vis_chair', XB['props'], (0.0, 0.0, 0.0)); XB['vis_wall'] = xbone_n('vis_wall', XB['props'], (0.0, 0.0, 0.0))
VISB = {XB[k] for k in ('vis_rim', 'iris_l', 'iris_r', 'vis_lids', 'vis_half', 'vis_low', 'vis_coins', 'vis_candy', 'vis_chair', 'vis_wall', 'plush')}
BILLB = set()
NBO = len(BONES); assert NBO <= 255
print('BONES', NBO, 'of which rig', NB)

def decompose(M, p):
    """M = T(p + t) R S T(-p)  ->  (t, q, s)"""
    L = M.to_3x3(); s = Vector((L.col[0].length, L.col[1].length, L.col[2].length))
    R = Matrix((L.col[0] / s[0], L.col[1] / s[1], L.col[2] / s[2])).transposed()
    q = R.to_quaternion(); t = M.translation - p + L @ p
    return t, q, s
def ray_x(y, z, x0):
    h = REST_BV.ray_cast(Vector((0.4, y, z)), Vector((-1, 0, 0)))
    return h[0].x if h[0] is not None else x0

# the iris in the game is one rigid piece: where it slides, fit it to the eye's own curve (tilt with the surface) and lift
# it clear of the skin everywhere, so no part of it sinks under the face as she glances aside (the preview conforms it per vertex)
_IRIS_PTS = {}
_IRIS_MEMO = {}
IRIS_STAND = []
IRIS_LAST = {}
LID_LIFT = 0.00048                                   # how far the lid pieces sit off the skin (neli_rig lid_piece)
RIM_LIFT = eyes_move.RIM_LIFT                        # and the lash rim
def iris_fit(nm, dy, dz, sc):
    key = (nm, round(dy, 5), round(dz, 5), round(sc, 3))
    if key in _IRIS_MEMO: IRIS_LAST[nm] = _IRIS_MEMO[key][1]; return _IRIS_MEMO[key][0]
    c = EYE_C[nm]
    if nm not in _IRIS_PTS: _IRIS_PTS[nm] = IRIS_REST[IRIS_OBJ[nm].name][::2]
    R0 = _IRIS_PTS[nm]
    Sp = np.c_[R0[:, 0], c.y + (R0[:, 1] - c.y) * sc, c.z + (R0[:, 2] - c.z) * sc]      # the disc, sized
    X = Sp + np.array([0.0, dy, dz])
    X[:, 0] = [ray_x(X[i, 1], X[i, 2], R0[i, 0] + (ray_x(c.y + dy, c.z + dz, c.x) - ray_x(c.y, c.z, c.x))) + eyes_move.IRIS_LIFT for i in range(len(X))]
    a0 = Sp.mean(0); b0 = X.mean(0); H = (Sp - a0).T @ (X - b0); U, _, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rm = Vt.T @ D @ U.T; tv = b0 - Rm @ a0
    got = Sp @ Rm.T + tv; lift = max(0.0, float((X[:, 0] - got[:, 0]).max())) + 0.00008
    surf = X[:, 0] - eyes_move.IRIS_LIFT; stand = float((got[:, 0] + lift - surf).max())          # its highest point off the skin
    IRIS_STAND.append((stand, _CAP.get('low', 0.0), round(dy, 4), round(dz, 4), nm))   # its highest point off the skin (the lids sit 0.00048 up)
    M = Matrix(((*Rm[0], tv[0] + lift), (*Rm[1], tv[1]), (*Rm[2], tv[2]), (0, 0, 0, 1)))
    A = M @ Matrix.Translation(c) @ Matrix.Diagonal((1, sc, sc, 1)) @ Matrix.Translation(-c)
    _IRIS_MEMO[key] = (A, stand); IRIS_LAST[nm] = stand; return A

# the brows in the game are rigid too: fitted to where the preview lays them on the forehead (each point on the skin, lifted),
# then lifted so no part sinks into the skin as they rise, tilt and draw in (they broke up and looked distorted)
_BROW_MEMO = {}
def brow_fit(nm, rz, tilt, inw):
    key = (nm, round(rz, 6), round(tilt, 3), round(inw, 6))
    if key in _BROW_MEMO: return _BROW_MEMO[key]
    sd = 1 if nm == 'brow_l' else -1; R0 = BROW_REST[nm][::2]; cy, cz = sd * 0.0318, 1.0680; ph = math.radians(-tilt if sd > 0 else tilt)
    dy0, dz0 = R0[:, 1] - cy, R0[:, 2] - cz
    y = cy + dy0 * math.cos(ph) - dz0 * math.sin(ph) - sd * inw; z = cz + dy0 * math.sin(ph) + dz0 * math.cos(ph) + rz
    X = np.c_[[ray_x(y[i], z[i], R0[i, 0]) + BROW_LIFT for i in range(len(R0))], y, z]
    a0 = R0.mean(0); b0 = X.mean(0); H = (R0 - a0).T @ (X - b0); U, _, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rm = Vt.T @ D @ U.T; tv = b0 - Rm @ a0
    got = R0 @ Rm.T + tv; lift = max(0.0, float((X[:, 0] - got[:, 0]).max()))
    A = Matrix(((*Rm[0], tv[0] + lift), (*Rm[1], tv[1]), (*Rm[2], tv[2]), (0, 0, 0, 1)))
    _BROW_MEMO[key] = A; return A

# ---------------- the sequences ----------------
# (anim id, clip, loops, move speed, blend ms). The custom moves ride stock emote ids, so the server's and the
# client's own Emotes.dbc already play them: no DBC edits.
# candy rides 199 (EatNoSheathe, emote 92): the game always plays EmoteEat (61) as a masked upper-body overlay over the
# stand, so its closed eyes never showed (Benilla creature_anim/select.rs route_oneshot, as the 1.12 client)
SEQS = [(0, clips.IDLE, True, 0.0, 300), (4, clips.WALK_C, True, 2.0, 250), (5, clips.RUN_C, True, 3.5, 250),
        (60, clips.TALK, False, 0, 250), (66, clips.BOW, False, 0, 250), (67, clips.WAVE, False, 0, 250),
        (68, clips.CURTSY, False, 0, 250), (64, clips.GASP, False, 0, 200), (65, clips.POUT, False, 0, 250),
        (199, clips.CANDY_C, False, 0, 250), (70, clips.LAUGH, False, 0, 250), (73, clips.STOMP, False, 0, 200),
        (74, clips.FLINCH, False, 0, 150), (75, clips.KNEEL, False, 0, 250), (76, clips.CLUTCH, False, 0, 250),
        (77, clips.CRY, False, 0, 250), (78, clips.PEEK, False, 0, 250), (79, clips.PRAY, False, 0, 300),
        (80, clips.CLAP, False, 0, 200), (81, clips.SIT_GROUND, False, 0, 300), (82, PLAY, False, 0, 300),
        (83, clips.SHY, False, 0, 250), (84, clips.COINS_C, False, 0, 250), (113, TWIRL, False, 0, 200),
        (185, clips.SIT_CHAIR, False, 0, 300), (186, clips.LANTERN_C, False, 0, 300),
        (99, 'sleep_down', False, 0, 200), (100, SLEEP, True, 0, 200), (101, 'sleep_up', False, 0, 200)]
if os.environ.get('M2QUICK'): SEQS = [s for s in SEQS if s[0] in (0, 4, 66, 100, 99)]

def plush_world(clip, t, G):
    if clip is SLEEP:
        k = 1.9 / 1.4; M = G[clips.CHEST] @ Matrix.Translation(PLUSH_AT) @ Matrix.Diagonal((k, k, k, 1))
        lo = min((M @ v.co).z for v in PLUSH.data.vertices[:128])
        return Matrix.Translation((0, 0, -lo)) @ M
    if clip is PLAY:
        return G[clips.CHEST] @ Matrix.Translation(pc(t)) @ Matrix.Rotation(math.radians(_tk(RK, t)[0]), 4, 'X')
    return None

def sample(clip, t):
    """one frame: (T, Q, S) arrays over the output bones, and the face/prop state"""
    frame_pose(clip, t)
    local = _CAP['local']; G = _CAP['Gf']; st = dict(blink=_CAP['blink'], low=_CAP['low'], props=_CAP['props'])
    T = np.zeros((NBO, 3)); Q = np.tile([0, 0, 0, 1.0], (NBO, 1)); S = np.ones((NBO, 3))
    for i, b in enumerate(BONES[:NB]):
        if b['old'] in local:
            tt, q, s = local[b['old']]; T[i] = tt[:]; Q[i] = (q.x, q.y, q.z, q.w); S[i] = s[:]
    IRIS_LAST.clear()
    for nm in ('eye_l', 'eye_r'):                       # the irises slide across the eye and shrink (wide-eyed)
        bi = XB.get('iris_' + nm[-1])
        if bi is None: continue
        dy, dz, sc = _CAP['eye'][nm]; c = EYE_C[nm]
        if _CAP['blink'] > 0.25:                         # blinks keep the iris exactly where it always sat, under their lids
            dx = ray_x(c.y + dy, c.z + dz, c.x) - ray_x(c.y, c.z, c.x)
            A = Matrix.Translation(c + Vector((dx, dy, dz))) @ Matrix.Diagonal((1, sc, sc, 1)) @ Matrix.Translation(-c)
        else: A = iris_fit(nm, dy, dz, sc)
        R_ = RW(IRIS_OBJ[nm]); tt, q, s = decompose(R_ @ A @ R_.inverted(), BONES[bi]['pivot'])
        T[bi] = tt[:]; Q[bi] = (q.x, q.y, q.z, q.w); S[bi] = s[:]
    for nm, o in BROW.items():                          # the brows lift, tilt and draw in
        rz, tilt, inw = _CAP['brow'][nm]
        A = brow_fit(nm, rz, tilt, inw)
        R_ = RW(o); tt, q, s = decompose(R_ @ A @ R_.inverted(), BONES[XB[nm]]['pivot'])
        T[XB[nm]] = tt[:]; Q[XB[nm]] = (q.x, q.y, q.z, q.w); S[XB[nm]] = s[:]
    PW = plush_world(clip, t, G)
    st['plush'] = PW is not None
    if PW is not None:
        B = PW @ Matrix.Translation(-PLUSH_REST); L = G[clips.CHEST].inverted() @ B
        tt, q, s = decompose(L, PLUSH_REST); bi = XB['plush']; T[bi] = tt[:]; Q[bi] = (q.x, q.y, q.z, q.w); S[bi] = s[:]
    ch = st['props'].get('chair')
    if ch: T[XB['props']] = (ch[0], 0.0, ch[1] - 0.32)
    b_, lo_, pr_ = st['blink'], st['low'], st['props']
    if b_ > 0.25 and lo_ > 0.5: b_, lo_ = 1.0, 0.0            # eyes squeezed shut (laugh, candy): the closed lids, no iris peeping through a slit
    shown = {'vis_rim': b_ <= 0.75, 'vis_lids': b_ > 0.75, 'vis_half': 0.25 < b_ <= 0.75, 'vis_low': lo_ > 0.5 and b_ <= 0.75, 'vis_coins': pr_.get('coins', 0) >= 0.5,
             'vis_candy': pr_.get('candy', 0) >= 0.5, 'vis_chair': bool(pr_.get('chair')), 'vis_wall': bool(pr_.get('wall')), 'plush': st['plush']}
    for k_, on in shown.items():
        if not on: S[XB[k_]] = (0.0, 0.0, 0.0)
    if b_ > 0.75:                                       # nothing of the open eye under closed lids
        for k_ in ('iris_l', 'iris_r'):
            if k_ in XB: S[XB[k_]] = (0.0, 0.0, 0.0)
    if IRIS_LAST:                                       # a fitted iris stands off the skin: the lash rim (whose skin masks the iris
        st_ = max(IRIS_LAST.values())                   # outside the eye) and the squint's lower lid stay in front of it, in order
        T[XB['vis_rim']] = (max(0.0, st_ - RIM_LIFT + 0.00012), 0.0, 0.0)
        if shown['vis_low']: T[XB['vis_low']] = (max(0.0, st_ - LID_LIFT + 0.00026), 0.0, 0.0)
    return T, Q, S, st

def lift(T, h):
    """raise the whole model by h (the bed): every root bone's translation"""
    for i, b in enumerate(BONES):
        if b['parent'] < 0 and b.get('name') != 'props': T[i, 2] += h
    return T

def shift(T, x, h):
    """move the whole model by (x, 0, h): every root bone's translation"""
    for i, b in enumerate(BONES):
        if b['parent'] < 0 and b.get('name') != 'props': T[i, 0] += x; T[i, 2] += h
    return T

def frames_of(clip):
    n = int(math.ceil(clip['dur'] * FPS - 1e-6)); ts = [min(i / FPS, clip['dur']) for i in range(n + 1)]
    return ts, [sample(clip, t) for t in ts]

def blend(a, b, u):
    Ta, Qa, Sa, sa = a; Tb, Qb, Sb, sb = b
    Q = np.empty_like(Qa)
    for i in range(NBO):
        qa = Quaternion((Qa[i, 3], *Qa[i, :3])); qb = Quaternion((Qb[i, 3], *Qb[i, :3])); q = qa.slerp(qb, u); Q[i] = (q.x, q.y, q.z, q.w)
    return Ta + (Tb - Ta) * u, Q, Sa + (Sb - Sa) * u, (sb if u >= 0.5 else sa)

# ---------------- sample everything ----------------
SEQDATA = []
stand0 = sample(clips.IDLE, 0.0)
for aid, clip, loops, spd, bl in SEQS:
    t1 = time.time()
    if clip in ('sleep_down', 'sleep_up'):                # climbing into bed from its side; getting out is the same, backwards
        ts, fr = frames_of(CLIMB); dur = CLIMB['dur']; name = clip
        if clip == 'sleep_up': fr = fr[::-1]
    else:
        ts, fr = frames_of(clip); dur = clip['dur']; name = clip['name']
        if clip is SLEEP: fr = [(shift(T.copy(), BED_X, BED_H), Q, S, st) for T, Q, S, st in fr]   # lying on the bed, where the climb ends
    SEQDATA.append(dict(aid=aid, name=name, loops=loops, speed=spd, blend=bl, dur=dur, ts=ts, frames=fr))
    print('SEQ', aid, name, len(ts), 'frames', '%.1fs' % (time.time() - t1), flush=True)

# ---------------- geometry ----------------
P = dict(np.load(EXP + '/' + LOOK + '/pieces.npz')); PR = dict(np.load(EXP + '/props/pieces.npz'))
# the pieces laid over her face (the lash rim round each eye, the lids, the brows, the flush) take the face's own smooth normals
# from the skin right under them, so the game lights them exactly as the face: no lighter rings round her eyes, no edges
from mathutils.bvhtree import BVHTree as _BVH
def _face_normals():
    co, tri, lv, nr = P['g_face|co'], P['g_face|tri'], P['g_face|lv'], P['g_face|nrm']
    vn = np.zeros((len(co), 3)); np.add.at(vn, lv, nr); vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    T_ = lv[tri]; return _BVH.FromPolygons([tuple(c) for c in co], [tuple(int(x) for x in t) for t in T_]), co, T_, vn
_FBV, _FCO, _FT, _FVN = _face_normals()
def _skin_normal(p):
    loc, _, k, _ = _FBV.find_nearest(Vector(p))
    a, b, c = (_FCO[_FT[k][i]] for i in range(3)); v0, v1, v2 = b - a, c - a, np.array(loc[:]) - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 or 1e-12
    w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
    n = w0 * _FVN[_FT[k][0]] + w1 * _FVN[_FT[k][1]] + w2 * _FVN[_FT[k][2]]; return n / (np.linalg.norm(n) + 1e-12)
# her neck and chest skin: normals smoothed over their neighbours (the low-poly chest lit as bands of light and dark lines)
def _smooth_skin_normals(nm, zmax=0.95, it=4):
    co, tri, lv, nr = P[nm + '|co'], P[nm + '|tri'], P[nm + '|lv'], P[nm + '|nrm']
    vn = np.zeros((len(co), 3)); np.add.at(vn, lv, nr); vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    key = np.round(co / 1e-5).astype(np.int64); _, grp = np.unique(key, axis=0, return_inverse=True); grp = grp.ravel()
    T_ = lv[tri]; E = np.r_[T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]; E = np.r_[E, E[:, ::-1]]
    w = np.clip((zmax + 0.02 - co[:, 2]) / 0.02, 0, 1)[:, None]          # full below zmax, easing off above it
    for _ in range(it):
        acc = vn.copy(); np.add.at(acc, E[:, 0], vn[E[:, 1]])
        g = np.zeros((grp.max() + 1, 3)); np.add.at(g, grp, acc); acc = g[grp]       # welded across UV seams
        acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-12
        vn = vn * (1 - w) + acc * w; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    sel = w[lv, 0] > 0; nr = nr.copy(); nr[sel] = vn[lv[sel]]; P[nm + '|nrm'] = nr
_smooth_skin_normals('g_face')
for _nm in ('eye_rim', 'lids', 'lid_half', 'lid_low', 'brow_l', 'brow_r', 'blush'):
    if _nm + '|co' in P:
        _vn = np.array([_skin_normal(c) for c in P[_nm + '|co']]); P[_nm + '|nrm'] = _vn[P[_nm + '|lv']]
def piece(src, nm):
    keys = [k for k in src if k.startswith(nm + '|')]
    return {k.split('|')[1]: src[k] for k in keys} if keys else None
VERTS = []          # (pos, nrm, uv, bi4, bw4)
SUBS = []           # dict(name, page, rf, trans, color, i0, n, v0, nv)
INDICES = []
def rigid(bone_out): return lambda v: ((bone_out, 0, 0, 0), (255, 0, 0, 0))
def skinned(vid):
    bi = [OLD2[int(x)] for x in BI[vid]]; w = np.array(BW[vid], float); w = w / max(1e-9, w.sum())
    q = np.floor(w * 255).astype(int); q[np.argmax(w)] += 255 - q.sum()
    return tuple(bi), tuple(int(x) for x in q)
def add_piece(name, pc_, page, rf, trans, color=-1, weight_of=None, mask=None, offset=None, uv_of=None):
    if pc_ is None: return
    co, tri, lv, uv, nrm = pc_['co'], pc_['tri'], pc_['lv'], pc_['uv'], pc_['nrm']
    if mask is not None: tri = tri[mask(pc_, tri)]
    if len(tri) == 0: return
    v0 = len(VERTS); remap = {}; idx = []
    for c in tri.ravel():
        vi = int(lv[c]); uc = uv_of(vi) if uv_of else (float(uv[c, 0]), 1.0 - float(uv[c, 1])); key = (vi, round(uc[0], 5), round(uc[1], 5), tuple(np.round(nrm[c], 3)))
        if key not in remap:
            remap[key] = len(VERTS) - v0
            p = co[vi] + (offset if offset is not None else 0)
            bi, bw = weight_of(vi)
            VERTS.append((tuple(p), tuple(nrm[c]), uc, bi, bw))
        idx.append(remap[key])
    SUBS.append(dict(name=name, page=page, rf=rf, trans=trans, color=color, i0=len(INDICES), n=len(idx), v0=v0, nv=len(VERTS) - v0))
    INDICES.extend(idx)
    print('GEO', name, len(tri), 'tris', len(VERTS) - v0, 'verts')
HEAD_O = OLD2[HEAD]
# texture pages 0 face, 1 hair, 2 dress, 3 fx, 4 props, 5 blush ramp, 6 brows; render flags 0 opaque, 1 two-sided, 2 two-sided alpha key, 3 two-sided alpha blend
# transparency groups
TRANS = ['always', 'lids', 'lid_half', 'lid_low', 'undershade', 'coins', 'candy', 'plush', 'chair', 'wall']
TI = {n: i for i, n in enumerate(TRANS)}
fpc = piece(P, 'g_face'); fsrc = fpc['src']
add_piece('face', fpc, 0, 0, TI['always'], weight_of=lambda v: skinned(int(fsrc[v])))
hpc = piece(P, 'g_hair'); hsrc = hpc['src']
add_piece('hair', hpc, 1, 2, TI['always'], weight_of=lambda v: skinned(int(hsrc[v])))
dpc = piece(P, 'g_dress'); dsrc = dpc['src']
# the night lantern: its glass, candle and flame light up (unlit, a warm page of their own) and a soft glow card sits round
# the flame (additive, crossed quads so it reads from every side)
GLOWM = {LANT + 1: 0, LANT + 2: 1, LANT + 3: 2} if LANT is not None else {}
_glow_tri = lambda pc_, tri: np.array([all(int(vmat[int(dsrc[int(pc_['lv'][c])])]) in GLOWM for c in t) for t in tri], bool)
add_piece('dress', dpc, 2, 1, TI['always'], weight_of=lambda v: skinned(int(dsrc[v])), mask=(lambda pc_, tri: ~_glow_tri(pc_, tri)) if GLOWM else None)
GLOW_PAGE = None
if GLOWM:
    GLOW_PAGE = 7
    add_piece('lantern_glow', dpc, GLOW_PAGE, 4, TI['always'], weight_of=lambda v: skinned(int(dsrc[v])), mask=_glow_tri,
              uv_of=lambda v: ((GLOWM[int(vmat[int(dsrc[v])])] + 0.5) / 4.0, 0.5))
    pass                                                # (the glow card is gone: in the game it stood as a thin line beside the lantern)
add_piece('eye_rim', piece(P, 'eye_rim'), 0, 3, TI['always'], weight_of=rigid(XB['vis_rim']))
add_piece('lid_half', piece(P, 'lid_half'), 0, 2, TI['always'], weight_of=rigid(XB['vis_half']))
add_piece('lid_low', piece(P, 'lid_low'), 0, 2, TI['always'], weight_of=rigid(XB['vis_low']))
add_piece('lids', piece(P, 'lids'), 0, 2, TI['always'], weight_of=rigid(XB['vis_lids']))
for k in ('irises', 'irises_b'):
    ip = piece(P, k)
    if ip is None: continue
    side = 'l' if ip['co'][:, 1].mean() > 0 else 'r'
    add_piece('iris_' + side, ip, 0, 3, TI['always'], weight_of=rigid(XB['iris_' + side]))
# the brows draw from their own painted texture at full resolution (page 6), not from the small islands baked into the face
# page: each vertex finds its spot on brow_tex.png from where it sits on the face, as the preview's brow material does
_BX0, _BY0, _BW, _BH = 320, 272, 1408, 320                      # the part of brow_tex.png (2048 square) the brow pieces cover
def _brow_uv(pc_):
    import face_tex as ft
    return lambda v: ((((pc_['co'][v][1] - ft.Y0) / ft.W) * 2048 - _BX0) / _BW, ((1 - (pc_['co'][v][2] - ft.Z0) / ft.W) * 2048 - _BY0) / _BH)
for nm in ('brow_l', 'brow_r'):
    bpc = piece(P, nm)
    if nm in XB and bpc is not None: add_piece(nm, bpc, 6, 3, TI['always'], weight_of=rigid(XB[nm]), uv_of=_brow_uv(bpc))
bp = piece(P, 'blush')
if bp is not None:                                       # the flush is a pink film whose strength is per vertex: the cheek and nose weights
    for nm_, key_, ci_ in (('blush', 'bw', 0), ('blush_nose', 'nw', 1)):  # become positions along a pink alpha ramp, as the preview's material reads them
        wv = bp.get(key_, np.zeros(len(bp['co'])))
        if wv.max() <= 0.01: continue
        keep = lambda pc_, tri, wv=wv: wv[pc_['lv'][tri]].max(1) > 0.004
        add_piece(nm_, bp, 5, 3, TI['always'], color=ci_, weight_of=rigid(HEAD_O), mask=keep, uv_of=lambda v, wv=wv: (float(min(1.0, max(0.0, wv[v]))) * 0.97 + 0.015, 0.5))
up = piece(P, 'undershade')
if up is not None:
    assert len(up['co']) == len(SHADE_V) + 1, (len(up['co']), len(SHADE_V))
    sk = OLD2[NEW['skirt']]
    add_piece('undershade', up, 3, 1, TI['undershade'], weight_of=lambda v: skinned(int(SHADE_V[v])) if v < len(SHADE_V) else ((sk, 0, 0, 0), (255, 0, 0, 0)))
add_piece('coins', piece(P, 'coins'), 3, 1, TI['always'], weight_of=rigid(XB['vis_coins']))
add_piece('candy', piece(P, 'candy'), 3, 1, TI['always'], weight_of=rigid(XB['vis_candy']))
add_piece('chair', piece(PR, 'chair'), 4, 1, TI['always'], weight_of=rigid(XB['vis_chair']))
add_piece('wall', piece(PR, 'wall'), 4, 1, TI['always'], weight_of=rigid(XB['vis_wall']))
add_piece('plush', piece(PR, 'plush'), 4, 1, TI['always'], weight_of=rigid(XB['plush']), offset=np.array(PLUSH_REST[:]))
# the index range starts are 16-bit: the largest piece goes last, so every start fits
_big = max(range(len(SUBS)), key=lambda k: SUBS[k]['n']); _order = [k for k in range(len(SUBS)) if k != _big] + [_big]
_NI = []; _NS = []
for k in _order:
    s_ = dict(SUBS[k]); _seg = INDICES[s_['i0']:s_['i0'] + s_['n']]; s_['i0'] = len(_NI); _NI.extend(_seg); _NS.append(s_)
SUBS[:] = _NS; INDICES[:] = _NI
assert SUBS[-1]['i0'] < 65536 and len(VERTS) < 65536, (SUBS[-1]['i0'], len(VERTS))
print('GEOMETRY', len(VERTS), 'verts', len(INDICES) // 3, 'tris', len(SUBS), 'submeshes')

# ---------------- textures ----------------
def blp_dxt(img, alpha):
    """BLP2, DXT3 (8-bit alpha) or DXT1 (opaque), every mip level"""
    fmt = 'DXT3' if alpha else 'DXT1'; w, h = img.size; levels = []; lw, lh = w, h; im = img.convert('RGBA')
    while True:
        lvl = im if (lw, lh) == (w, h) else im.resize((lw, lh), Image.LANCZOS)
        b = io.BytesIO(); lvl.save(b, 'DDS', pixel_format=fmt); levels.append(b.getvalue()[128:])
        if lw == 1 and lh == 1: break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
    levels = levels[:16]; pos = 20 + 64 + 64 + 1024; offs, sizes = [], []
    for d in levels: offs.append(pos); sizes.append(len(d)); pos += len(d)
    offs += [0] * (16 - len(offs)); sizes += [0] * (16 - len(sizes))
    out = bytearray(b'BLP2') + struct.pack('<I', 1) + struct.pack('<BBBB', 2, 8 if alpha else 0, 1 if alpha else 0, 1)
    out += struct.pack('<II', w, h) + struct.pack('<16I', *offs) + struct.pack('<16I', *sizes) + bytes(1024)
    for d in levels: out += d
    return bytes(out)
PAGES = [('Face', EXP + '/' + LOOK + '/face.png', True), ('Hair', EXP + '/' + LOOK + '/hair.png', True),
         ('Dress', EXP + '/' + LOOK + '/dress.png', False), ('Fx', EXP + '/' + LOOK + '/fx.png', True), ('Props', EXP + '/props/props.png', False),
         ('Blush', EXP + '/props/blush.png', True), ('Brow', EXP + '/props/brow.png', True)]
Image.open('/home/claude/neli/brow_tex.png').convert('RGBA').crop((_BX0, _BY0, _BX0 + _BW, _BY0 + _BH)).resize((1024, 256), Image.LANCZOS).save(EXP + '/props/brow.png')
TEXNAMES = []
if GLOW_PAGE is not None:                               # the lantern's light: glass, candle and flame swatches, then the glow card's soft disc
    _g = np.zeros((64, 256, 4), np.float32)
    for i_, c_ in enumerate(((255, 168, 72), (255, 236, 196), (255, 214, 120))): _g[:, i_ * 64:(i_ + 1) * 64] = (*c_, 255)
    yy, xx = np.mgrid[0:64, 0:64]; rr = np.hypot((xx + 0.5) / 32 - 1, (yy + 0.5) / 32 - 1); fa = np.clip(1 - rr, 0, 1) ** 2.2
    _g[:, 192:256] = np.dstack([np.full((64, 64), 255.0), np.full((64, 64), 170.0), np.full((64, 64), 80.0), 255 * 0.6 * fa])
    Image.fromarray(_g.astype(np.uint8), 'RGBA').save(EXP + '/props/glow.png'); PAGES.append(('Glow', EXP + '/props/glow.png', True))
# where every texel of a page sits on her (for the skin's grain) and which texels are islands at all (for the gap fill)
PAGE_PIECES = {'Face': ['g_face', 'eye_rim', 'lids', 'lid_half', 'lid_low', 'irises', 'irises_b'], 'Hair': ['g_hair'], 'Dress': ['g_dress'],
               'Fx': ['blush', 'undershade', 'coins', 'candy']}
from PIL import ImageFilter as _IF
def page_maps(pg, W_, H_):
    lst = [(P[n + '|co'], P[n + '|tri'], P[n + '|lv'], P[n + '|uv']) for n in PAGE_PIECES[pg] if n + '|co' in P]
    pos, cov = raster(lst, W_, H_)
    grow = np.asarray(Image.fromarray((cov * 255).astype(np.uint8)).filter(_IF.MaxFilter(5))) > 0
    return pos, cov, grow
def texel_size(pg, W_):
    co, tri, lv, uv = P['g_' + pg.lower() + '|co'], P['g_' + pg.lower() + '|tri'], P['g_' + pg.lower() + '|lv'], P['g_' + pg.lower() + '|uv']
    A3 = np.linalg.norm(np.cross(co[lv[tri[:, 1]]] - co[lv[tri[:, 0]]], co[lv[tri[:, 2]]] - co[lv[tri[:, 0]]]), axis=1)
    U = uv[tri] * W_; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]; A2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    ok = A2 > 1; return float(np.median(np.sqrt(A3[ok] / A2[ok])))
def match_lids(img):
    """the lid pieces (closed, half, squint) and the lash rim: their plain skin takes the face's own skin colour round that
    eye (a ring 9-16 mm from its centre, the painted eye and its shading left out), their lash lines and shading kept as a
    darkening of it, so closed eyes show no lighter, darker or white patch round them"""
    a = np.asarray(img.convert('RGBA')).astype(np.float32); H_, W_ = a.shape[:2]
    fco, ftri, flv, fuv = P['g_face|co'], P['g_face|tri'], P['g_face|lv'], P['g_face|uv']
    fpos, fcov = raster([(fco, ftri, flv, fuv)], W_, H_); fw, _ = soft_w(a[..., :3])
    sk_tone = np.median(a[..., :3][fcov & (fw > 0.9)], 0); TONE = {}
    for sd, nm_e in ((1, 'eye_l'), (-1, 'eye_r')):
        ec = np.array(_EW[nm_e][:]) if nm_e in _EW else np.array([0.08, sd * 0.029, 1.046])
        d = np.linalg.norm(fpos - ec, axis=2)
        ring = fcov & (d > 0.009) & (d < 0.016) & (fw > 0.95) & (np.abs(a[..., :3] - sk_tone).max(2) < 22)
        TONE[sd] = np.median(a[..., :3][ring], 0) if ring.sum() > 50 else sk_tone
    print('LIDS skin round the eyes', {k: v.round(1) for k, v in TONE.items()})
    for nm in ('lids', 'lid_half', 'lid_low', 'eye_rim'):
        if nm + '|co' not in P: continue
        pos, cov = raster([(P[nm + '|co'], P[nm + '|tri'], P[nm + '|lv'], P[nm + '|uv'])], W_, H_)
        ys, xs = np.where(cov); rgb = a[ys, xs, :3]; ws, _ = soft_w(rgb)
        if (ws > 0.8).sum() <= 20: continue
        base = np.median(rgb[ws > 0.8], 0)
        close = np.clip(1 - np.abs(rgb - base).max(1) / 60.0, 0, 1)
        tone = np.where((pos[ys, xs, 1] > 0)[:, None], TONE[1], TONE[-1])
        f = np.clip(rgb / base, 0, 1.08)
        if nm != 'eye_rim':                             # the lid's soft shadow fades out before the piece's own edge (lash lines stay)
            ec = np.where((pos[ys, xs, 1] > 0)[:, None], np.array(_EW.get('eye_l', Vector((0.08, 0.029, 1.046)))[:]), np.array(_EW.get('eye_r', Vector((0.08, -0.029, 1.046)))[:]))
            dd = np.linalg.norm((pos[ys, xs] - ec)[:, 1:], axis=1); fade = np.clip((0.0115 - dd) / 0.003, 0, 1)[:, None]
            soft = (f.min(1) > 0.6)[:, None]; f = np.where(soft, 1 + (f - 1) * fade, f)
        want = tone * f
        w = (ws * close)[:, None]; a[ys, xs, :3] = rgb * (1 - w) + want * w
        if nm == 'eye_rim':                             # past where an iris can reach (13.5 mm) the rim's plain skin fades clear: no edge
            ec = np.where((pos[ys, xs, 1] > 0)[:, None], np.array(_EW.get('eye_l', Vector((0.08, 0.029, 1.046)))[:]), np.array(_EW.get('eye_r', Vector((0.08, -0.029, 1.046)))[:]))
            dd = np.linalg.norm((pos[ys, xs] - ec)[:, 1:], axis=1); out_ = np.clip((dd - 0.0135) / 0.0065, 0, 1)
            plain = ws * close * np.clip(1 - np.abs(f.mean(1) - 1) / 0.12, 0, 1)
            a[ys, xs, 3] = a[ys, xs, 3] * (1 - plain * out_)
        print('LIDS matched', nm, len(ys), 'texels, base', base.round(1), 'w mean %.2f' % w.mean())
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
_N_LOOK = base_tone(Image.open(EXP + '/' + LOOK + '/face.png'))      # one base tone for both of the look's skin pages
print('SKIN base tone', _N_LOOK, 'texel', texel_size('Face', 1024))
_H_GRAIN = 2.5 * texel_size('Face', 1024)
_pk = [round(255 * ((c * 12.92) if c <= 0.0031308 else (1.055 * c ** (1 / 2.4) - 0.055))) for c in BLUSH_TINT['pink'][:3]]
_ramp = Image.new('RGBA', (64, 8)); _ramp.putdata([(*_pk, int(round(255 * x / 63))) for y in range(8) for x in range(64)]); _ramp.save(EXP + '/props/blush.png')
for pg, path, al in PAGES:
    nm = 'Neli%s.blp' % pg if pg in ('Props', 'Blush', 'Brow') else 'Neli%s_%s.blp' % (CAP, pg)
    img_ = Image.open(path)
    if pg in PAGE_PIECES:
        pos_, cov_, grow_ = page_maps(pg, *img_.size)
        if pg in ('Face', 'Dress') and os.environ.get('MOMSKIN', '1') == '1': img_ = reskin3d(img_, pos_, cov_, _N_LOOK, _H_GRAIN)   # her mother's skin (neli_skin.py)
        if pg == 'Face': img_ = match_lids(img_)
        img_ = fill_gaps(img_, grow_)
    open(GAME + '/Creature/Neli/' + nm, 'wb').write(blp_dxt(img_, al)); TEXNAMES.append(MPQDIR + nm)
    os.makedirs('/tmp/neli_tex', exist_ok=True); img_.save('/tmp/neli_tex/' + nm.replace('.blp', '.png'))     # what the game preview draws with

# ---------------- tracks ----------------
class Buf:
    def __init__(self): self.b = bytearray(0x144)
    def add(self, data, align=16):
        while len(self.b) % align: self.b.append(0)
        o = len(self.b); self.b += data; return o
    def put(self, ofs, fmt, *v): struct.pack_into(fmt, self.b, ofs, *v)
BUF = Buf()
def arr(ofs, items_bytes, count):
    o = BUF.add(items_bytes) if count else 0; BUF.put(ofs, '<II', count, o)
SEQ_START = []; cur = 0
for s in SEQDATA:
    SEQ_START.append(cur); cur += int(round(s['dur'] * 1000)) + 500
def track_bytes(per_seq, vfmt, interp, eps):
    """per_seq: [(times_ms, values)] for each sequence -> (header 28 bytes data writer). Drops repeats within a sequence."""
    times, vals, ranges = [], [], []
    for si, (tms, vs) in enumerate(per_seq):
        lo = len(times)
        if len(vs) and max(np.abs(np.asarray(v) - np.asarray(vs[0])).max() for v in vs) < eps: tms, vs = tms[:1], vs[:1]
        for tm, v in zip(tms, vs): times.append(SEQ_START[si] + tm); vals.append(v)
        ranges.append((lo, max(lo, len(times) - 1)))
    return interp, times, vals, ranges
def write_track(ofs, tr, vfmt):
    interp, times, vals, ranges = tr
    BUF.put(ofs, '<Hh', interp, -1)
    if not times:
        BUF.put(ofs + 4, '<6I', 0, 0, 0, 0, 0, 0); return
    ro = BUF.add(b''.join(struct.pack('<II', *r) for r in ranges))
    to = BUF.add(struct.pack('<%dI' % len(times), *times))
    vo = BUF.add(b''.join(struct.pack(vfmt, *(v if hasattr(v, '__len__') else (v,))) for v in vals))
    BUF.put(ofs + 4, '<6I', len(ranges), ro, len(times), to, len(vals), vo)
EMPTY = (0, [], [], [])
def bone_channel(bi, ch):
    ident = {0: np.zeros(3), 1: np.array([0, 0, 0, 1.0]), 2: np.ones(3)}[ch]
    per = []; anyv = False
    for s in SEQDATA:
        vs = []; prev = None
        for fr in s['frames']:
            v = fr[ch][bi].copy()
            if ch == 1:
                v = v / (np.linalg.norm(v) or 1.0)
                if prev is not None and np.dot(prev, v) < 0: v = -v
                prev = v
            if np.abs(v - ident).max() > 1e-5: anyv = True
            vs.append(tuple(float(x) for x in v))
        tms = [int(round(t * 1000)) for t in s['ts']]
        if ch == 2 and bi in VISB:                      # a switch: hold the old scale until 1 ms before the new one (no growing lids)
            nt, nv = [], []
            for k, (tm, v) in enumerate(zip(tms, vs)):
                if k and v != vs[k - 1] and tm - 1 > tms[k - 1]: nt.append(tm - 1); nv.append(vs[k - 1])
                nt.append(tm); nv.append(v)
            tms, vs = nt, nv
        per.append((tms, vs))
    return track_bytes(per, None, 1, 1e-5) if anyv else EMPTY
def scalar_track(fn, interp=0):
    per = []
    for s in SEQDATA:
        vs = [fn(fr[3], s) for fr in s['frames']]
        per.append(([int(round(t * 1000)) for t in s['ts']], vs))
    return track_bytes(per, None, interp, 1e-4)

# ---------------- write the file ----------------
H = BUF; H.b[0:8] = b'MD20' + struct.pack('<I', 256)
name = ('Neli' + CAP).encode() + b'\0'; arr(0x08, name, len(name)); H.put(0x10, '<I', 0); H.put(0x14, '<II', 0, 0)
# sequences
seqb = b''; LOOKUP = {}
allv = np.array([v[0] for v in VERTS]); vmin = allv.min(0); vmax = allv.max(0); vrad = float(np.linalg.norm((vmax - vmin) / 2))
for i, s in enumerate(SEQDATA):
    st = SEQ_START[i]; en = st + int(round(s['dur'] * 1000))
    lift_ = BED_H if s['aid'] in (99, 100, 101) else 0.0
    seqb += struct.pack('<HHIIfIhHIII', s['aid'], 0, st, en, float(s['speed']), 0 if s['loops'] else 1, 32767, 0, 0, 0, s['blend'])
    seqb += struct.pack('<6ff', *(vmin + np.array([BED_X if lift_ else 0.0, 0, 0])), *(vmax + np.array([0, 0, lift_])), vrad) + struct.pack('<hH', -1, 0)
    LOOKUP.setdefault(s['aid'], i)
arr(0x1C, seqb, len(SEQDATA))
nl = max(208, max(LOOKUP) + 1); lk = [LOOKUP.get(a, -1) for a in range(nl)]
arr(0x24, struct.pack('<%dh' % nl, *lk), nl)
arr(0x2C, b''.join(struct.pack('<HH', a, 0) for a in range(nl)), nl)
# bones
KIDKEY = (22, 23, -1, -1, 11, 12, 21, 28, -1, -1, -1, -1, 47, -1, -1, -1, -1, 45, -1, -1, -1, 37, 1, -1, -1, -1, 0)
KEY = [OLD2[k] if k >= 0 else -1 for k in KIDKEY]
FLAGS0 = {}
try:
    _kb = open('/home/claude/adults/HumanFemaleKid.m2', 'rb').read(); _n, _o = struct.unpack_from('<II', _kb, 0x34)
    for i in range(_n): FLAGS0[i] = struct.unpack_from('<I', _kb, _o + i * 108 + 4)[0]
except Exception: pass
bone_rec_ofs = H.add(bytes(108 * NBO)); H.put(0x34, '<II', NBO, bone_rec_ofs)
for i, b in enumerate(BONES):
    r = bone_rec_ofs + i * 108
    kb = KEY.index(i) if i in KEY else -1
    trs = [bone_channel(i, ch) for ch in range(3)]
    fl = FLAGS0.get(b['old'], 0) if b['old'] is not None and b['old'] < 52 else 0
    if any(t[1] for t in trs): fl |= 0x200
    if i in BILLB: fl |= 0x8
    H.put(r, '<iIhH', kb, fl, b['parent'], 0)
    write_track(r + 12, trs[0], '<3f'); write_track(r + 40, trs[1], '<4f'); write_track(r + 68, trs[2], '<3f')
    H.put(r + 96, '<3f', *b['pivot'])
arr(0x3C, struct.pack('<%dh' % len(KEY), *KEY), len(KEY))
# vertices
vb = bytearray()
for p, n, uv, bi, bw in VERTS:
    vb += struct.pack('<3f4B4B3f2f2f', *p, *bw, *bi, *n, *uv, 0.0, 0.0)
arr(0x44, bytes(vb), len(VERTS))
# view 0
view_ofs = H.add(bytes(44)); H.put(0x4C, '<II', 1, view_ofs)
nvt = len(VERTS)
arr(view_ofs + 0, struct.pack('<%dH' % nvt, *range(nvt)), nvt)
arr(view_ofs + 8, struct.pack('<%dH' % len(INDICES), *[i_ + SUBS[k]['v0'] for k in range(len(SUBS)) for i_ in INDICES[SUBS[k]['i0']:SUBS[k]['i0'] + SUBS[k]['n']]]), len(INDICES))
arr(view_ofs + 16, b''.join(struct.pack('<4B', *v[3]) for v in VERTS), nvt)
subb = b''; tub = b''
for k, s in enumerate(SUBS):
    cen = allv[s['v0']:s['v0'] + s['nv']].mean(0)
    subb += struct.pack('<10H3f', 0, 0, s['v0'], s['nv'], s['i0'], s['n'], NBO, 0, 4, 0, *cen)
    tub += struct.pack('<HHHHhHHHHHHH', 16, 0, k, k, s['color'], s['rf'], 0, 1, s['page'], 0, s['trans'], 0)
arr(view_ofs + 24, subb, len(SUBS)); arr(view_ofs + 32, tub, len(SUBS)); H.put(view_ofs + 40, '<I', NBO)
# colours: 0 cheek flush, 1 nose flush (tint rgb, strength alpha)
PINK = np.array(BLUSH_TINT['pink'][:3])
def tint(st, s): return tuple(float(x) for x in np.array(BLUSH_TINT.get(st['props'].get('blushtint', 'pink'), BLUSH_TINT['pink'])[:3]) / PINK)
col_ofs = H.add(bytes(0x38 * 2)); H.put(0x54, '<II', 2, col_ofs)
for ci, key in enumerate(('blush', 'blushnose')):
    write_track(col_ofs + ci * 0x38, scalar_track(tint, 1), '<3f')
    write_track(col_ofs + ci * 0x38 + 0x1C, scalar_track(lambda st, s, key=key: int(round(min(1.0, st['props'].get(key, 0.0) * BLUSH_MAX) * 32767)), 1), '<h')
# textures
tex_ofs = H.add(bytes(16 * len(TEXNAMES))); H.put(0x5C, '<II', len(TEXNAMES), tex_ofs)
for i, tn in enumerate(TEXNAMES):
    nb_ = tn.encode() + b'\0'; no = H.add(nb_, 4); H.put(tex_ofs + i * 16, '<IIII', 0, 0, len(nb_), no)
# transparency (visibility) tracks
def vis(n):
    def f(st, s):
        b, lo, pr = st['blink'], st['low'], st['props']
        v = {'always': 1, 'lids': b > 0.75, 'lid_half': 0.25 < b <= 0.75, 'lid_low': lo > 0.5 and b <= 0.75, 'undershade': bool(pr.get('undershade')),
             'coins': pr.get('coins', 0) >= 0.5, 'candy': pr.get('candy', 0) >= 0.5, 'plush': st.get('plush', False), 'chair': bool(pr.get('chair')), 'wall': bool(pr.get('wall'))}[n]
        return 32767 if v else 0
    return f
tr_ofs = H.add(bytes(0x1C * len(TRANS))); H.put(0x64, '<II', len(TRANS), tr_ofs)
for i, n in enumerate(TRANS):
    if n == 'always':
        per = [([0], [32767]) for _ in SEQDATA]; write_track(tr_ofs + i * 0x1C, track_bytes(per, None, 0, 1e-4), '<h')
    else:
        write_track(tr_ofs + i * 0x1C, scalar_track(vis(n), 0), '<h')
arr(0x7C, struct.pack('<%dh' % len(TEXNAMES), *([-1] * len(TEXNAMES))), len(TEXNAMES))
RF = [(0, 0), (4, 0), (4, 1), (4, 2), (5, 0), (0x15, 4)]      # ... 4 unlit two-sided (lantern glass), 5 unlit additive, no depth write (its glow)
arr(0x84, b''.join(struct.pack('<HH', *r) for r in RF), len(RF))
arr(0x8C, struct.pack('<%dH' % NBO, *range(NBO)), NBO)
arr(0x94, struct.pack('<%dH' % len(TEXNAMES), *range(len(TEXNAMES))), len(TEXNAMES))
arr(0x9C, struct.pack('<H', 0), 1)
arr(0xA4, struct.pack('<%dH' % len(TRANS), *range(len(TRANS))), len(TRANS))
arr(0xAC, struct.pack('<h', -1), 1)
H.put(0xB4, '<6ff', *vmin, *vmax, vrad); H.put(0xD0, '<6ff', *vmin, *vmax, vrad)
# attachments: the kid's, on the same bones (hands, shoulders, head)
KIDATT = [(1, 48, (-0.0229, -0.1928, 0.4980)), (2, 49, (-0.0282, 0.1967, 0.4977)), (15, 19, (0.0637, 0.0007, 0.7843)), (16, 20, (-0.0675, -0.0016, 0.7894)),
          (17, 37, (0.0993, 0.0003, 0.9853)), (18, 1, (0.0580, 0.0, 1.5488)), (19, 2, (0.0, 0.0, 0.0)), (20, 3, (0.0675, 0.0, 1.2333))]
ab = b''
for aid_, bone_, pos in KIDATT:
    ab += struct.pack('<IHH3f', aid_, OLD2[bone_], 0, *pos) + struct.pack('<Hh6I', 0, -1, 0, 0, 0, 0, 0, 0)
arr(0x104, ab, len(KIDATT))
al = [-1] * 21
for i, (aid_, _, _) in enumerate(KIDATT): al[aid_] = i
arr(0x10C, struct.pack('<21h', *al), 21)
# portrait camera: the kid's, its single keys copied
kb = open('/home/claude/adults/HumanFemaleKid.m2', 'rb').read(); co_ = struct.unpack_from('<I', kb, 0x128)[0]
cam = bytearray(kb[co_:co_ + 0x7c]); cam_ofs = H.add(bytes(0x7c)); H.b[cam_ofs:cam_ofs + 0x7c] = cam; H.put(0x124, '<II', 1, cam_ofs)
for off, vs in ((0x10, 36), (0x38, 36), (0x60, 12)):
    n_t, o_t, n_v, o_v = struct.unpack_from('<IIII', kb, co_ + off + 12)
    H.put(cam_ofs + off + 4, '<II', 0, 0)
    to = H.add(kb[o_t:o_t + 4 * n_t]); vo = H.add(kb[o_v:o_v + vs * n_v]); H.put(cam_ofs + off + 12, '<IIII', n_t, to, n_v, vo)
arr(0x12C, struct.pack('<h', 0), 1)
out = GAME + '/Creature/Neli/Neli%s.m2' % CAP
if IRIS_STAND:
    _sq = [r for r in set(IRIS_STAND) if r[1] > 0.5]; _op = [r for r in set(IRIS_STAND) if r[1] <= 0.5]
    for nm_, L_ in (('squint', _sq), ('open', _op)):
        if L_: print('IRIS_STAND', nm_, len(L_), 'max', max(L_), 'at rest', [r for r in L_ if r[2] == 0 and r[3] == 0][:2])
open(out, 'wb').write(bytes(H.b))
print('WROTE', out, len(H.b), 'bytes', '%.0fs' % (time.time() - T0))
