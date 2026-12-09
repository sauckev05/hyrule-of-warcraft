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
BROWS = os.environ.get('BROWS', '1') == '1'                       # the brows as their own moving pieces
if BROWS: os.environ['FACE_TEX'] = '/home/claude/neli/face_tex_white_nb%s.png' % ('_closed' if os.environ.get('MOUTHCLOSED', '1') == '1' else '')   # mouth_closed.py: her lips shut
_LIDSFX = '_nb' if BROWS else ''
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
def _eye_plane(s):
    """the face across the white of the eye is a slanted plane with a soft hollow: fit depth x = x0 + a*dy + b*dz + c*dz^2
    so the iris can slide along it (in the game: a translation on the eye bone)"""
    from mathutils.bvhtree import BVHTree
    skin = [list(p.vertices) for p in ME.polygons if p.material_index == 3]
    bv = BVHTree.FromPolygons([v.co for v in ME.vertices], skin)
    ey, ez = s * eyes_move.EYE_Y, eyes_move.EYE_Z - 0.0002
    rows = []
    for i in range(-6, 7):
        for j in range(-3, 4):
            dy, dz = i * 0.0012, j * 0.0012
            h = bv.ray_cast(Vector((0.4, ey + dy, ez + dz)), Vector((-1, 0, 0)))
            if h[0] is not None: rows.append((1.0, dy, dz, dz * dz, h[0].x))
    A = np.array([r[:4] for r in rows]); b = np.array([r[4] for r in rows])
    x0, a, bz, c = np.linalg.lstsq(A, b, rcond=None)[0]
    dev = np.abs(A @ np.array([x0, a, bz, c]) - b).max()
    print('eye plane', s, 'x0 %.4f a %.3f b %.3f c %.1f  max dev %.5f' % (x0, a, bz, c, dev))
    return (x0, a, bz, c), Vector((x0 + eyes_move.IRIS_LIFT, ey, ez))
EYE_FIT = {}; EYE_C = {}
for s, nm in ((1, 'eye_l'), (-1, 'eye_r')):
    fit, cen = _eye_plane(s); add_bone(nm, HEAD, cen); EYE_FIT[nm] = fit; EYE_C[nm] = cen
add_bone('elbow_hl', 22, KIDB[31]['pivot'])                          # elbow helpers: turn half as far as the forearm, so a bent elbow keeps its volume
add_bone('elbow_hr', 23, KIDB[32]['pivot'])
add_bone('neck', NECK, (-0.022, 0.0, 0.950))                          # a real neck: the head sits on it, the choker rides it
KIDB[HEAD]['parent'] = NEW['neck']
add_bone('clav_l', NECK, (-0.024, 0.022, 0.905))                     # collarbones: the shoulders can lift and roll
add_bone('clav_r', NECK, (-0.024, -0.022, 0.905))
KIDB[22]['parent'] = NEW['clav_l']; KIDB[23]['parent'] = NEW['clav_r']
add_bone('choker_out', len(KIDB) - 3, (0.0, 0.0, 0.0))                       # when she moves: eases the front of the choker and the crescent out from her throat
add_bone('blink', HEAD, (0.0, 0.0, eyelid.EYE_Z + eyelid.AT))         # the lids close downward from their top edge
add_bone('pendant', NECK, (0.0, 0.0, 0.0))                             # pivot set below, at the crescent's loop
add_bone('lantern', HAND_R, (-0.02, -0.212, 0.491))                   # where the bail ring passes through her fingers
add_bone('skirt', PELVIS, (0.0, 0.0, 0.70))                          # the bell skirt: gathers shorter and wider (kneeling, sitting) about the waist
add_bone('skirt_l', NEW['skirt'], KIDB[14]['pivot'])                 # the skirt over each thigh: turns with the thigh (copied, like the elbow helpers)
add_bone('skirt_r', NEW['skirt'], KIDB[15]['pivot'])
for _sd, _th, _kn in (('l', 14, 17), ('r', 15, 18)):                  # the front of the skirt over each thigh, and the part that hangs from the knee
    add_bone('skf_' + _sd, NEW['skirt'], KIDB[_th]['pivot']); add_bone('skh_' + _sd, NEW['skf_' + _sd], KIDB[_kn]['pivot'])
# forearm twist and wrist helpers: a turned hand spreads its roll down the forearm in thirds, and a bent wrist keeps its
# volume with a half-bending helper (like the elbows). In the game: helper bones whose keys the exporter derives from the hand.
for _sd, _fo, _wr in (('l', 31, 42), ('r', 32, 43)):
    for _k in (1, 2, 3): add_bone('tw%s%d' % (_sd, _k), _fo, KIDB[_wr]['pivot'])
    add_bone('wr%s' % _sd, _fo, KIDB[_wr]['pivot'])
exec(open('/home/claude/neli/hair_bones.py').read())
for _sd, _th in (('l', 14), ('r', 15)):                               # the back of the skirt over each leg: swings back to clear her heel
    add_bone('skb_' + _sd, NEW['skirt'], KIDB[_th]['pivot'])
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
    for vi in p.vertices: vmat[vi] = max(vmat[vi], p.material_index)
def kd_from(points):
    t = KDTree(len(points))
    for i, p in enumerate(points): t.insert(p, i)
    t.balance(); return t
KSRC = [tuple(p) for p in kpos]
_KIDHAIR = {29, 30, 40, 41, 35, 36, 37, 38, 39}               # the kid's own pigtails and eyelids: Neli doesn't have them -> her head
def _kw(v):
    out = {}
    for w, b in zip(v['w'], v['bi']):
        if not w: continue
        b = HEAD if b in _KIDHAIR else b; out[b] = out.get(b, 0.0) + w / 255.0
    return out
KW = [_kw(v) for v in k.verts]
kkd = kd_from(KSRC)
ARMB = {22, 31, 42, 44, 45, 50, 23, 32, 43, 46, 47, 51}
_arm_i = [i for i, w in enumerate(KW) if sum(x for b, x in w.items() if b in ARMB) >= 0.5]
_body_i = [i for i, w in enumerate(KW) if i not in set(_arm_i)]
_arm_set = set(_arm_i)
_body_i = [i for i in range(len(KW)) if i not in _arm_set]
akd = kd_from([KSRC[i] for i in _arm_i]); AW = [KW[i] for i in _arm_i]
bkd = kd_from([KSRC[i] for i in _body_i]); BW_ = [KW[i] for i in _body_i]
_ARMZ = [(0.886, 0.125), (0.726, 0.166), (0.575, 0.202), (0.524, 0.231), (0.479, 0.227), (0.42, 0.22)]
def arm_y(z):
    if z >= _ARMZ[0][0]: return _ARMZ[0][1]
    for (z0, y0), (z1, y1) in zip(_ARMZ, _ARMZ[1:]):
        if z1 <= z <= z0: return y0 + (y1 - y0) * (z0 - z) / (z0 - z1)
    return _ARMZ[-1][1]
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
SKIRT = {5, 6, 7, 8}
SKIRT_W = SKIRT | ({NS['COAT_I'] + 1} if NS.get('COAT_I') is not None else set())   # weighted like the bell skirt: the night coat too (its back panels swing with her heels)
SKIRT_BACK = float(os.environ.get('SKIRTBACK', '0.9')); SK_SPLIT = float(os.environ.get('SKSPLIT', '0.16'))        # how much of the back of the skirt rides the back panels
BELT = 10
LPOS = NS.get('LPOS') if 'LPOS' in NS else None
_lant_c = Vector((-0.02, -0.212, 0.44))
NECK_K = 0.4
def neck_hb(z, K=0.4, x=0.0):
    """how much the neck follows the head: even across the choker's band and well above it (z 0.925-0.982), so the choker
    and the skin round it move as one; the chin and jaw (in front) go with the head"""
    if x > 0.05 and z > 0.955: return max(K, ss(0.955, 0.975, z))
    if z < 0.905: return 0.0
    if z < 0.925: return K * ss(0.905, 0.925, z)
    if z <= 0.982: return K
    return K + (1 - K) * ss(0.982, 1.005, z)
BODICE_I = {j for j, mt in enumerate(ME.materials) if mt is not None and 'bodice' in mt.name.lower()} if os.environ.get('BODICEFIX', '1') == '1' else set()
W = []
pend_pts = []
CHOKER_V = []
for i, p in enumerate(V):
    x, y, z = p; m = vmat[i]
    COAT_V = m in SKIRT_W and m not in SKIRT                                    # the night coat (no belt hides where the skirt weights end)
    if m in SKIRT_W and z < (0.80 if COAT_V else 0.745): base = near(bkd, BW_, p)   # the skirt never follows her hands
    elif m in BODICE_I: base = near(bkd, BW_, p)                              # the bodice (black chest of the dress): chest and spine only, never the arms
    elif LOOK == 'day' and (m == 13 or (m == 12 and abs(y) > 0.1 and z < 0.86)):   # puffed sleeves and their cuffs: upper arm and shoulder only, blended smoothly
        sb = 22 if y > 0 else 23; eb = 31 if y > 0 else 32
        S_ = KIDB[sb]['pivot']; E_ = KIDB[eb]['pivot']; ax = E_ - S_
        tt = (Vector(p) - S_).dot(ax) / ax.length_squared
        wa = ss(-0.10, 0.30, tt); base = {sb: wa, NEW['clav_l' if y > 0 else 'clav_r']: 1.0 - wa}
    elif m == 1 or m == NS.get('SLEEVE_I', -99) or (0.40 < z < 0.93 and abs(y) >= arm_y(z) - 0.035): base = near(akd, AW, p)   # sleeves, hands: arm only
    elif 0.40 < z < 0.93: base = near(bkd, BW_, p)                              # torso and hips: never the arms
    else: base = near(kkd, KW, p)
    if LANT is not None and (LANT <= m <= LANT + 3 or (m == 11 and (Vector(p) - _lant_c).length < 0.075)):
        w = {NEW['lantern']: 1.0}
    elif (m == 11 and 0.88 < z < 0.96 and x > 0.02 and abs(y) < 0.03) or (CHOKER_I is not None and m in (CHOKER_I, 11) and z > 0.9 and abs(y) < 0.1):
        w = None; CHOKER_V.append(i)                                    # choker and crescent: weighted like the neck skin under them (second pass)
    elif m == BELT or (m == 11 and 0.66 < z < 0.75):                    # the ribbon belt, its buckle and the bow at the back: the waist, never the skirt
        q = Vector((x, y, 0.705)); r_ = math.hypot(x, y)
        if r_ > 1e-6: q = Vector((x / r_ * min(r_, 0.10), y / r_ * min(r_, 0.10), 0.705))
        w = near(bkd, BW_, q, 6)
    elif EAR_I is not None and m == EAR_I:
        w = {HEAD: 1.0}
    elif m == 4 and HAIR_ON:                                        # hair: on the head, hanging from it on the five hair chains
        w = hair_weights(p)
    elif m == 4:                                                    # hair: on the head above, settling onto the back and shoulders below (never the arms)
        hb = ss(0.90, 0.99, z); w = mix(near(bkd, BW_, p), {HEAD: 1.0}, hb)
    elif z > 0.905 and abs(y) < 0.095 and x > -0.13 and m in (3, 4, -1):
        band = {NEW['neck']: 1.0}                                        # the neck round the choker rides the neck bone
        if x > 0.05 and z > 0.955: w = mix(band, near(fkd, FW, p, 3), ss(0.955, 0.975, z))   # chin and jaw go with the head
        elif z < 0.925: w = mix(base, band, ss(0.905, 0.925, z))
        elif z <= 0.982: w = band
        else: w = mix(band, near(fkd, FW, p, 3), ss(0.982, 1.005, z))
    elif m in SKIRT_W and z < (0.80 if COAT_V else 0.745):           # the bell skirt: hips at the waist, more and more the thighs toward the hem
        lo = ss(0.68, 0.30, z) * float(os.environ.get('SKIRTLEG', '0.35')); tl = 0.5 + 0.5 * max(-1.0, min(1.0, y / 0.07))
        ws = ss(0.70, 0.40, z)                                       # how much the skirt bone's gather reaches this ring
        fr = ss(-0.03, 0.09, x)                                       # the front of the skirt lies over the thighs (and drapes from the knees when she sits)
        lb = lo * (1 - fr); lf = ss(0.66, 0.46, z) * fr; hk = ss(0.42, 0.33, z)
        bk = ss(0.66, 0.34, z) * SKIRT_BACK * (1 - fr) * (1 - ss(0.0, 0.06, x)); lb *= 1 - SKIRT_BACK    # the back panel takes over from the thigh copy
        L_ = lb + lf + bk; tb = ss(-SK_SPLIT, SK_SPLIT, y)                     # a soft split at the back seam, so it never tears open
        w = {PELVIS: (1.0 - L_) * (1.0 - ws), NEW['skirt']: (1.0 - L_) * ws, NEW['skirt_l']: lb * tl, NEW['skirt_r']: lb * (1 - tl),
             NEW['skb_l']: bk * tb, NEW['skb_r']: bk * (1 - tb),
             NEW['skf_l']: lf * (1 - hk) * tl, NEW['skf_r']: lf * (1 - hk) * (1 - tl), NEW['skh_l']: lf * hk * tl, NEW['skh_r']: lf * hk * (1 - tl)}
        if COAT_V: w = mix(w, base, ss(0.66, 0.80, z))                # the coat eases into the body's own weights over the hips: no ledge
    else:
        w = base
    if w is None: W.append(None); continue
    top = sorted(w.items(), key=lambda q: -q[1])[:4]; s_ = sum(q[1] for q in top) or 1.0
    W.append([(b, q / s_) for b, q in top])
# the choker and crescent: the very same blend as the neck band under them, so they ride it as one piece
CHOKER_OUT = 0.0018                                                   # how far the front comes out while she moves (m)
for i in CHOKER_V:
    x_, y_, z_ = V[i]
    if vmat[i] == CHOKER_I:                                            # the band: most at the front, nothing at the sides and back
        th = math.atan2(y_, x_ + 0.01); wo = max(0.0, math.cos(th)) ** 2
    else: wo = 1.0                                                     # the crescent and its loop move out with the front
    W[i] = [(NEW['neck'], 1 - wo), (NEW['choker_out'], wo)]
    W[i] = [(b, q) for b, q in W[i] if q > 1e-6]
# elbows: what was shared between upper arm and forearm moves onto the half-turning helper (no caving in when bent)
_chokerset = set(CHOKER_V)
for i, ws in enumerate(W):
    x_, y_, z_ = V[i]
    if i in _chokerset or vmat[i] == 4 or vmat[i] in BODICE_I or z_ < 0.78 or abs(y_) < 0.045: continue
    if any(b in (NEW['neck'], HEAD, JAW) for b, q in ws): continue
    c = ss(0.045, 0.10, abs(y_)) * ss(0.78, 0.86, z_)
    if c <= 0: continue
    cb = NEW['clav_l' if y_ > 0 else 'clav_r']; d = {}
    for b, q in ws:
        if b in (NECK, 13): d[b] = d.get(b, 0.0) + q * (1 - c); d[cb] = d.get(cb, 0.0) + q * c
        else: d[b] = d.get(b, 0.0) + q
    top = sorted(d.items(), key=lambda q: -q[1])[:4]; s_ = sum(q[1] for q in top) or 1.0
    W[i] = [(b, q / s_) for b, q in top]
EZ = float(os.environ.get('ELBOWZONE', '0.045'))
for i, ws in enumerate(W if os.environ.get('ELBOWHELP', '1') == '1' else []):
    d = dict(ws)
    for up, fo, hp in ((22, 31, NEW['elbow_hl']), (23, 32, NEW['elbow_hr'])):
        wu, wf = d.get(up, 0.0), d.get(fo, 0.0)
        if vmat[i] == 1 and (wu > 0 or wf > 0) and wu + wf > 0.6:      # arm skin round the elbow: the bend spread smoothly over the zone
            S_, E_, Wr_ = KIDB[up]['pivot'], KIDB[fo]['pivot'], KIDB[{31: 42, 32: 43}[fo]]['pivot']
            P_ = Vector(V[i]); a1 = (E_ - S_).normalized(); a2 = (Wr_ - E_).normalized()
            sd = (P_ - E_).dot(a2) if (P_ - E_).dot(a2) > 0 else (P_ - E_).dot(a1)
            if abs(sd) < EZ:
                a = ss(-EZ, EZ, sd); rest = 1.0 - wu - wf
                if a <= 0.5: nu, nh, nf = 1 - 2 * a, 2 * a, 0.0
                else: nu, nh, nf = 0.0, 2 - 2 * a, 2 * a - 1
                tot = wu + wf; d[up] = nu * tot; d[hp] = d.get(hp, 0.0) + nh * tot; d[fo] = nf * tot
                continue
        if wu > 0 and wf > 0:
            mid = 2 * min(wu, wf); d[up] = wu - mid / 2; d[fo] = wf - mid / 2; d[hp] = d.get(hp, 0.0) + mid
    top = sorted(((b, q) for b, q in d.items() if q > 1e-6), key=lambda q: -q[1])[:4]; s_ = sum(q[1] for q in top) or 1.0
    W[i] = [(b, q / s_) for b, q in top]
WZ = float(os.environ.get('WRISTZONE', '0.022'))
for i, ws in enumerate(W if os.environ.get('TWIST', '1') == '1' else []):
    if vmat[i] != 1 or ws is None: continue
    d = dict(ws); P_ = Vector(V[i]); hit = False
    for sd, fo, wr in (('l', 31, 42), ('r', 32, 43)):
        wf, wh = d.get(fo, 0.0), d.get(wr, 0.0)
        if wf <= 0 and wh <= 0: continue
        E_, Wr_ = KIDB[fo]['pivot'], KIDB[wr]['pivot']; ax = Wr_ - E_; L_ = ax.length; ax = ax / L_
        sdist = (P_ - Wr_).dot(ax)
        chain = [fo] + [NEW['tw%s%d' % (sd, k)] for k in (1, 2, 3)]
        if wf > 0:                                                      # forearm: the roll grows from the elbow to the wrist
            u = max(0.0, min(1.0, (P_ - E_).dot(ax) / L_)) * 3; j = min(2, int(u)); f = u - j
            d[fo] = 0.0; d[chain[j]] = d.get(chain[j], 0.0) + wf * (1 - f); d[chain[j + 1]] = d.get(chain[j + 1], 0.0) + wf * f
            hit = True
        if abs(sdist) < WZ:                                             # round the wrist: full twist -> half bend -> the hand
            t3, hw = chain[3], NEW['wr' + sd]; tot = d.get(t3, 0.0) + d.get(wr, 0.0)
            if tot > 0.6:
                a_ = ss(-WZ, WZ, sdist)
                if a_ <= 0.5: n3, nh, nw = 1 - 2 * a_, 2 * a_, 0.0
                else: n3, nh, nw = 0.0, 2 - 2 * a_, 2 * a_ - 1
                d[t3] = n3 * tot; d[hw] = d.get(hw, 0.0) + nh * tot; d[wr] = nw * tot; hit = True
    if hit:
        top = sorted(((b, q) for b, q in d.items() if q > 1e-6), key=lambda q: -q[1])[:4]; s_ = sum(q[1] for q in top) or 1.0
        W[i] = [(b, q / s_) for b, q in top]
if pend_pts:
    pp = np.array(pend_pts); KIDB[NEW['pendant']]['pivot'] = Vector((pp[:, 0].mean(), 0.0, pp[:, 2].max()))
BI = np.zeros((NV, 4), int); BW = np.zeros((NV, 4))
for i, ws in enumerate(W):
    for j, (b, q) in enumerate(ws): BI[i, j] = b; BW[i, j] = q

# ---------- 3b. extra eyelids: the upper lid half down (in-between blink frame) and the lower lid raised (sly look) ----------
import lids_tex
def lid_piece(name, img, upper, NU=28, NV=12, lift=0.00026):
    from mathutils.bvhtree import BVHTree
    skin = [list(p.vertices) for p in ME.polygons if p.material_index == 3]
    bv = BVHTree.FromPolygons([v.co for v in ME.vertices], skin)
    LV, LF = [], []
    for sd in (1, -1):
        base = len(LV); ex = sd * lids_tex.F.EYE_Y
        for j in range(NV + 1):
            for i in range(NU + 1):
                t = -1.06 + 2.12 * i / NU; tc = max(-1.0, min(1.0, t))
                if upper: a, b = lids_tex.top(sd, tc) + 0.0035, lids_tex.half_line(sd, tc)
                else: a, b = lids_tex.bot(sd, tc) - 0.0035, lids_tex.low_line(sd, tc)
                z = a + (b - a) * j / NV; y = ex + sd * t * lids_tex.F.HW
                h = bv.ray_cast(Vector((0.4, y, z)), Vector((-1, 0, 0)))
                x = h[0].x if h[0] is not None else 0.08
                dout = (z - lids_tex.top(sd, tc)) if upper else (lids_tex.bot(sd, tc) - z)
                fade = max(0.0, min(1.0, (0.0032 - dout) / 0.0012))       # beyond the lash line its edge slips under the skin-coloured rim, so no edge shows
                fade = min(fade, min(i, NU - i) / 2.0)
                LV.append((x + 0.0001 + (lift - 0.0001) * fade * fade * (3 - 2 * fade), y, z))
        for j in range(NV):
            for i in range(NU):
                q = [base + j * (NU + 1) + i, base + j * (NU + 1) + i + 1, base + (j + 1) * (NU + 1) + i + 1, base + (j + 1) * (NU + 1) + i]
                p0, p1, p3 = (Vector(LV[k]) for k in (q[0], q[1], q[3]))
                if (p1 - p0).cross(p3 - p0).x < 0: q = q[::-1]
                LF.append(q)
    me = bpy.data.meshes.new(name); me.from_pydata(LV, [], LF); me.update()
    mt = NS['mat'](name, (0.86, 0.68, 0.56)); NS['face_mat'].apply(mt, img=img); me.materials.append(mt)
    for p in me.polygons: p.use_smooth = True
    eyes_move._smooth_from_head(me, OB, 3)                          # shaded with the face's own smooth normals, so it matches her skin
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
LID_HALF = lid_piece('lid_half', '/home/claude/neli/face_lid_half_full%s.png' % _LIDSFX, True, lift=0.00048)   # over the eye's top lash line
LID_LOW = lid_piece('lid_low', '/home/claude/neli/face_lid_low_full%s.png' % _LIDSFX, False, lift=0.00048)
def blush_piece(name='blush', NU=40, NV=28, lift=0.0008):
    """a flush that comes and goes on her cheeks: a thin piece laid on the skin over each cheek, pink fading to nothing
    at its edges (in the game: a cheek geoset with an animated transparency track)"""
    from mathutils.bvhtree import BVHTree
    skin = [list(p.vertices) for p in ME.polygons if p.material_index == 3]
    bv = BVHTree.FromPolygons([v.co for v in ME.vertices], skin)
    LV, LF, WT, NW = [], [], [], []
    for sd in (1, -1, 0):                                                  # both cheeks, then the tip of her nose (for crying)
        base = len(LV)
        if sd == 0: cy, cz, hy, hz = 0.0, 1.0125, 0.0105, 0.0095
        else: cy, cz, hy, hz = sd * 0.0375, 1.0200, 0.0215, 0.0150
        for j in range(NV + 1):
            for i in range(NU + 1):
                y = cy + hy * (2 * i / NU - 1); z = cz + hz * (2 * j / NV - 1)
                z = min(z, 1.0325)
                h = bv.ray_cast(Vector((0.4, y, z)), Vector((-1, 0, 0)))
                x = h[0].x if h[0] is not None else 0.06
                LV.append((x + lift, y, z))
                if sd == 0:
                    dy, dz = (y - cy) / 0.0075, (z - cz) / 0.0065
                    WT.append(0.0); NW.append(math.exp(-1.8 * (dy * dy + dz * dz)))
                else:
                    dy, dz = (y - cy) / 0.0175, (z - cz) / 0.0115
                    WT.append(math.exp(-1.7 * (dy * dy + dz * dz)) * max(0.0, min(1.0, (1.0325 - z) / 0.004))); NW.append(0.0)
        for j in range(NV):
            for i in range(NU):
                q = [base + j * (NU + 1) + i, base + j * (NU + 1) + i + 1, base + (j + 1) * (NU + 1) + i + 1, base + (j + 1) * (NU + 1) + i]
                p0, p1, p3 = (Vector(LV[k]) for k in (q[0], q[1], q[3]))
                if (p1 - p0).cross(p3 - p0).x < 0: q = q[::-1]
                LF.append(q)
    me = bpy.data.meshes.new(name); me.from_pydata(LV, [], LF); me.update()
    at = me.attributes.new('bw', 'FLOAT', 'POINT'); at.data.foreach_set('value', WT)
    an = me.attributes.new('nw', 'FLOAT', 'POINT'); an.data.foreach_set('value', NW)
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nt = mt.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    pb = N.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (0.93, 0.36, 0.47, 1); pb.inputs['Roughness'].default_value = 0.6
    atn = N.new('ShaderNodeAttribute'); atn.attribute_name = 'bw'
    val = N.new('ShaderNodeValue'); val.name = 'strength'; val.outputs[0].default_value = 0.0
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(atn.outputs['Fac'], mul.inputs[0]); nt.links.new(val.outputs[0], mul.inputs[1])
    atn2 = N.new('ShaderNodeAttribute'); atn2.attribute_name = 'nw'
    val2 = N.new('ShaderNodeValue'); val2.name = 'nose'; val2.outputs[0].default_value = 0.0
    mul2 = N.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'
    nt.links.new(atn2.outputs['Fac'], mul2.inputs[0]); nt.links.new(val2.outputs[0], mul2.inputs[1])
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; add.use_clamp = True
    nt.links.new(mul.outputs[0], add.inputs[0]); nt.links.new(mul2.outputs[0], add.inputs[1])
    pb.name = 'tint'
    nt.links.new(add.outputs[0], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(pb.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    me.materials.append(mt)
    for p in me.polygons: p.use_smooth = True
    eyes_move._smooth_from_head(me, OB, 3)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
BLUSH = blush_piece()
BLUSH_MAX = float(os.environ.get('BLUSHMAX', '0.62'))                    # how strong the flush gets at its fullest
BLUSH_TINT = {'pink': (0.93, 0.36, 0.47, 1), 'angry': (0.88, 0.16, 0.20, 1), 'cry': (0.90, 0.24, 0.30, 1)}   # shy/happy, angry, crying

# ---------- 3c. brows: their own painted pieces on two brow bones (raise, lower, slide in, tilt) ----------
BROW = {}
BROW_LIFT = 0.0006                                                     # above the eyes' rim, so a lowered brow never slips under it
def brow_piece(sd, NU=34, NV=10):
    from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons([v.co for v in ME.vertices], [list(p.vertices) for p in ME.polygons if p.material_index == 3])
    LV, LF, UV = [], [], []
    for j in range(NV + 1):
        for i in range(NU + 1):
            y = sd * (0.0115 + 0.0420 * i / NU); z = 1.0555 + 0.0215 * j / NV
            h = bv.ray_cast(Vector((0.4, y, z)), Vector((-1, 0, 0)))
            LV.append(((h[0].x if h[0] is not None else 0.08) + BROW_LIFT, y, z))
            UV.append(((y - face_tex_mod.Y0) / face_tex_mod.W, (z - face_tex_mod.Z0) / face_tex_mod.W))
    for j in range(NV):
        for i in range(NU):
            q = [j * (NU + 1) + i, j * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i]
            p0, p1, p3 = (Vector(LV[k]) for k in (q[0], q[1], q[3]))
            if (p1 - p0).cross(p3 - p0).x < 0: q = q[::-1]
            LF.append(q)
    me = bpy.data.meshes.new('brow'); me.from_pydata(LV, [], LF); me.update()
    me.materials.append(BROW_MAT); uvl = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
    eyes_move._smooth_from_head(me, OB, 3)
    o = bpy.data.objects.new('brow_l' if sd > 0 else 'brow_r', me); bpy.context.collection.objects.link(o)
    return o
if BROWS:
    import face_tex as face_tex_mod
    BROW_MAT = eyes_move.iris_material('/home/claude/neli/brow_tex.png'); BROW_MAT.name = 'brows'
    BROW['brow_l'] = brow_piece(1); BROW['brow_r'] = brow_piece(-1)
BROW_STATE = {'brow_l': (0.0, 0.0, 0.0), 'brow_r': (0.0, 0.0, 0.0)}    # (raise m, inner end up deg, slide in m)

# ---------- 3d. props: a few gold coins resting in her right palm (shown only when a clip asks for them) ----------
def coin_prop(center=(-0.016, -0.1975, 0.497), n=3):
    """three small gold coins lying flat on her right palm (the palm faces her side at rest, so the coins face +y)"""
    V_, F_ = [], []
    for k in range(n):
        cx, cy, cz = center[0] + 0.0030 * (k - 1), center[1] + 0.0011 * k, center[2] + 0.0028 * (k - 1)
        r, h, N = 0.0068, 0.0011, 20
        base = len(V_)
        for yy in (cy, cy + h):
            for j in range(N):
                a = j / N * 2 * math.pi; V_.append((cx + r * math.cos(a), yy, cz + r * math.sin(a)))
        for j in range(N):
            jn = (j + 1) % N; F_.append([base + j, base + jn, base + N + jn, base + N + j])
        F_.append([base + j for j in range(N)]); F_.append([base + N + j for j in range(N)][::-1])
    me = bpy.data.meshes.new('coins'); me.from_pydata(V_, [], F_); me.update()
    mt = bpy.data.materials.new('gold'); mt.use_nodes = True; pb = mt.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.95, 0.66, 0.22, 1); pb.inputs['Metallic'].default_value = 1.0; pb.inputs['Roughness'].default_value = 0.3
    me.materials.append(mt)
    o = bpy.data.objects.new('coins', me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
COINS = coin_prop() if LOOK == 'day' else None
def chair_prop(front=-0.02, depth=0.29, width=0.34, seat=0.32, back=0.36):
    """a plain wooden chair for the sitting previews (in the game she sits on the world's own chairs)"""
    V_, F_ = [], []
    def box(x0, x1, y0, y1, z0, z1):
        b = len(V_)
        for z in (z0, z1):
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): V_.append((x, y, z))
        F_.extend([[b, b + 3, b + 2, b + 1], [b + 4, b + 5, b + 6, b + 7], [b, b + 1, b + 5, b + 4], [b + 1, b + 2, b + 6, b + 5], [b + 2, b + 3, b + 7, b + 6], [b + 3, b, b + 4, b + 7]])
    x0, x1, hw, lt = front - depth, front, width / 2, 0.028
    box(x0, x1, -hw, hw, seat - 0.03, seat)                                   # seat
    for lx in (x0, x1 - lt):
        for ly in (-hw, hw - lt): box(lx, lx + lt, ly, ly + lt, 0.0, seat - 0.03)   # legs
    for ly in (-hw, hw - lt): box(x0, x0 + lt, ly, ly + lt, seat, seat + back)        # back posts
    box(x0, x0 + lt, -hw, hw, seat + back - 0.07, seat + back)                       # top rail
    box(x0, x0 + lt, -hw, hw, seat + back * 0.45, seat + back * 0.45 + 0.04)         # middle rail
    me = bpy.data.meshes.new('chair'); me.from_pydata(V_, [], F_); me.update()
    mt = bpy.data.materials.new('wood'); mt.use_nodes = True; pb = mt.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.32, 0.18, 0.09, 1); pb.inputs['Roughness'].default_value = 0.6
    me.materials.append(mt)
    o = bpy.data.objects.new('chair', me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
CHAIR = chair_prop()
def candy_prop(center=(-0.014, -0.186, 0.497)):
    """a little wrapped sweet held in her right fingers: a round candy with the wrapper twisted at both ends"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0085)
    for sd in (-1, 1):                                                       # twisted wrapper ends (along y, across her palm)
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0055, radius2=0.0012, depth=0.0085)
        bmesh.ops.rotate(bm, verts=r['verts'], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90 * sd), 3, 'X'))
        bmesh.ops.translate(bm, verts=r['verts'], vec=(0, sd * 0.0105, 0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)                     # built in place (like the coins), so it rides the hand from its rest spot
    me = bpy.data.meshes.new('candy'); bm.to_mesh(me); bm.free()
    mt = bpy.data.materials.new('candy'); mt.use_nodes = True; pb = mt.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.95, 0.35, 0.55, 1); pb.inputs['Roughness'].default_value = 0.25
    me.materials.append(mt)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('candy', me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
CANDY = candy_prop()
def wall_prop():
    """a plain stone wall for the peeking preview (in the game she hides behind the world's own walls and trees)"""
    me = bpy.data.meshes.new('wall'); x0, x1, y0, y1, h = 0.31, 0.41, -0.95, 0.29, 1.35
    V_ = [(x, y, z) for z in (0, h) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    F_ = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    me.from_pydata(V_, [], F_); me.update()
    mt = bpy.data.materials.new('stone'); mt.use_nodes = True; pb = mt.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1); pb.inputs['Roughness'].default_value = 0.9
    me.materials.append(mt)
    o = bpy.data.objects.new('wall', me); bpy.context.collection.objects.link(o); o.hide_render = True
    return o
WALL = wall_prop()

# ---------- 4. materials keep their painting where it was at rest ----------
def add_rest(me):
    co = np.array([v.co[:] for v in me.vertices], dtype=np.float32)
    a = me.attributes.get('rest_co') or me.attributes.new('rest_co', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', co.ravel())
    cn = np.array([n.vector[:] for n in me.corner_normals], dtype=np.float32)
    b = me.attributes.get('rest_no') or me.attributes.new('rest_no', 'FLOAT_VECTOR', 'CORNER'); b.data.foreach_set('vector', cn.ravel())
for o in (OB, RIM, IRIS, LIDS, LID_HALF, LID_LOW) + tuple(BROW.values()):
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
SK_ANKLE = {sd: next(KIDB[i]['pivot'] for i in range(len(KIDB)) if KIDB[i]['parent'] == kn and KIDB[i]['pivot'][2] < 0.15) for sd, kn in (('l', 17), ('r', 18))}
SK_BK = float(os.environ.get('SKBK', '1.05')); SK_BC = float(os.environ.get('SKBC', '0.12'))
def euler_q(r): return Euler([math.radians(a) for a in r], 'XYZ').to_quaternion()
ELBOW_BULGE = float(os.environ.get('ELBOWBULGE', '0.12'))
def pose_matrices(local):
    """local: bone -> (t, q, s); extra bones default to rest. Returns world matrices (pivot-centred, M2 style)."""
    G = [None] * NB
    co = local.get('_choker_out', 0.0)
    local[NEW['choker_out']] = (Vector((CHOKER_OUT * co, 0.0, 0.0)), Quaternion(), Vector((1, 1, 1)))
    sk = local.get('_skirt', (1.0, 1.0))
    local[NEW['skirt']] = (Vector(), Quaternion(), Vector((sk[0], sk[0], sk[1])))
    for hp, fo in (('skirt_l', 14), ('skirt_r', 15)):
        if fo in local: local[NEW[hp]] = (local[fo][0], local[fo][1], Vector((1, 1, 1)))
    sit = local.get('_skirtsit', 0.0)
    for sd, fo in (('l', 14), ('r', 15)):                                 # front panels: a third of the thigh's swing; seated, all of it, pressed onto the lap
        q = local[fo][1] if fo in local else Quaternion()
        qf = Quaternion().slerp(q, 0.35 + 0.65 * sit); sx = 1.0 - 0.6 * sit
        local[NEW['skf_' + sd]] = (Vector(), qf, Vector((sx, 1, 1)))
        # ...and from the knee it hangs straight down, close in front of the shins (the z scale undoes the lap panel's squeeze,
        # which after the thigh's turn acts up-and-down)
        local[NEW['skh_' + sd]] = (Vector(), Quaternion().slerp(qf.inverted(), sit), Vector((1.0 - 0.65 * sit, 1, 1.0 + (1.0 / sx - 1.0) * sit)))
    for sd, th, kn in (('l', 14, 17), ('r', 15, 18)):                   # back panels: as far back as her heel goes (with the knee's bend), at least a third of the thigh's swing
        qt = local[th][1] if th in local else Quaternion(); qk = local[kn][1] if kn in local else Quaternion()
        H_ = KIDB[th]['pivot']; K_ = KIDB[kn]['pivot']; A_ = SK_ANKLE[sd]
        Kp = H_ + qt @ (K_ - H_); Ap = Kp + (qt @ qk) @ (A_ - K_ + Vector((-0.045, 0.0, -0.01)))
        d = Ap - H_; phi = math.atan2(-d.x, -d.z)                        # > 0: the heel is behind her hip
        th_ = max(0.35 * phi, SK_BK * phi - SK_BC) if phi > 0 else 0.35 * phi
        local[NEW['skb_' + sd]] = (Vector(), Quaternion(Vector((0, 1, 0)), th_), Vector((1, 1, 1)))
    for sd, fo, wr in (('l', 31, 42), ('r', 32, 43)):                 # split the hand's turn into roll (down the forearm) and bend (at the wrist)
        if wr not in local: continue
        q = local[wr][1]; ax = (KIDB[wr]['pivot'] - KIDB[fo]['pivot']).normalized()
        pr = Vector((q.x, q.y, q.z)).dot(ax); T = Quaternion((q.w, *(ax * pr)))
        if T.magnitude < 1e-6: T = Quaternion()
        else: T.normalize()
        Sw = q @ T.inverted()                                              # q = swing @ twist
        for k in (1, 2, 3): local[NEW['tw%s%d' % (sd, k)]] = (Vector(), Quaternion().slerp(T, k / 3.0), Vector((1, 1, 1)))
        local[NEW['wr' + sd]] = (Vector(), Quaternion().slerp(Sw, 0.5) @ T, Vector((1, 1, 1)))
    for hp, fo in (('elbow_hl', 31), ('elbow_hr', 32)):
        if fo in local:                                                   # half the turn; and the more the elbow bends, the fuller it gets (no thin, folded elbow)
            bnd = min(1.0, local[fo][1].angle / math.radians(100)); g = 1.0 + ELBOW_BULGE * bnd * bnd
            local[NEW[hp]] = (Vector(), Quaternion().slerp(local[fo][1], 0.5), Vector((g, g, g)))
    for i in CHILDREN_ORDER:
        p = KIDB[i]['pivot']; t, q, s = local.get(i, (Vector(), Quaternion(), Vector((1, 1, 1))))
        M = Matrix.Translation(p + t) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1.0)) @ Matrix.Translation(-p)
        par = KIDB[i]['parent']
        G[i] = (G[par] @ M) if par >= 0 else M
    return G
REST_V = V.copy()
from mathutils.bvhtree import BVHTree as _BVH
REST_BV = _BVH.FromPolygons([Vector(p) for p in REST_V], [list(p.vertices) for p in ME.polygons if p.material_index == 3])
IRIS_REST = {o.name: np.array([v.co[:] for v in o.data.vertices]) for o in (IRIS_L, IRIS_R) if o is not None}
REST_WORLD = {o.name: o.matrix_world.copy() for o in (RIM, IRIS_L, IRIS_R, LIDS, CANDLE, LID_HALF, LID_LOW, COINS, CANDY) + tuple(BROW.values()) if o is not None}
PROPS = {'coins': 0.0}
BROW_REST = {nm: np.array([v.co[:] for v in o.data.vertices]) for nm, o in BROW.items()}
# a dark "shade" inside the skirt: the skirt's own shape drawn a little smaller in near-black and closed across the hem,
# so nothing under the dress shows (used while she lies down; in the game a geoset turned on for those animations)
def _make_shade(shrink=0.88):
    ZC = float(os.environ.get('SHADEZ', '0.26'))                      # the shade starts this high inside the dress (well above the hem)
    sp = [p for p in ME.polygons if p.material_index in SKIRT and min(REST_V[v][2] for v in p.vertices) > ZC]
    if not sp: return None, np.array([], int), np.array([], int), 0          # a look with no bell skirt (the night coat): no shade
    vids = sorted({v for p in sp for v in p.vertices}); rm = {v: i for i, v in enumerate(vids)}
    P0 = REST_V[vids]; cx, cy = P0[:, 0].mean(), P0[:, 1].mean()
    P = P0.copy(); P[:, 0] = cx + (P0[:, 0] - cx) * shrink; P[:, 1] = cy + (P0[:, 1] - cy) * shrink
    faces = [[rm[v] for v in p.vertices] for p in sp]
    from collections import Counter
    ec = Counter(tuple(sorted((f[k], f[(k + 1) % len(f)]))) for f in faces for k in range(len(f)))
    zmin = P[:, 2].min(); ring = [e for e, n in ec.items() if n == 1 and P[e[0], 2] < zmin + 0.05 and P[e[1], 2] < zmin + 0.05]
    c = len(P); P = np.vstack([P, [[cx, cy, zmin]]])
    faces += [[e[0], e[1], c] for e in ring]
    me = bpy.data.meshes.new('undershade'); me.from_pydata([tuple(p) for p in P], [], faces); me.update()
    m = bpy.data.materials.new('undershade'); m.use_nodes = True; pb = m.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.015, 0.012, 0.022, 1); pb.inputs['Roughness'].default_value = 1.0
    for p_ in me.polygons: p_.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new('undershade', me); bpy.context.collection.objects.link(o); o.hide_render = True
    ringv = sorted({v for e in ring for v in e})
    return o, np.array(vids), np.array(ringv), c
SHADE, SHADE_V, SHADE_RING, SHADE_C = _make_shade()
SHADE_REST = np.array([v.co[:] for v in SHADE.data.vertices]) if SHADE else None
def apply_pose(G, blink=0.0, low=0.0):
    mats = np.array([np.array(g) for g in G])                       # NB x 4 x 4
    hv = np.c_[REST_V, np.ones(NV)]
    out = np.zeros((NV, 3))
    for j in range(4):
        Mj = mats[BI[:, j]]                                         # NV x 4 x 4
        out += BW[:, j:j + 1] * np.einsum('nij,nj->ni', Mj, hv)[:, :3]
    ME.vertices.foreach_set('co', out.astype(np.float32).ravel()); ME.update()
    if SHADE: SHADE.hide_render = not PROPS.get('undershade')
    if SHADE and PROPS.get('undershade'):
        hs = np.c_[SHADE_REST[:-1], np.ones(len(SHADE_V))]; so = np.zeros((len(SHADE_V), 3))
        for j in range(4):
            so += BW[SHADE_V, j:j + 1] * np.einsum('nij,nj->ni', mats[BI[SHADE_V, j]], hs)[:, :3]
        so = np.vstack([so, so[SHADE_RING].mean(0)])                  # the hem cap's centre sits in the middle of the deformed hem
        SHADE.data.vertices.foreach_set('co', so.astype(np.float32).ravel()); SHADE.data.update()
    if RIM: RIM.matrix_world = G[HEAD] @ REST_WORLD[RIM.name]
    bs = PROPS.get('blush', 0.0); bn = PROPS.get('blushnose', 0.0); BLUSH.hide_render = max(bs, bn) < 0.01; BLUSH.matrix_world = G[HEAD]
    _bn = BLUSH.data.materials[0].node_tree.nodes
    _bn['strength'].outputs[0].default_value = bs * BLUSH_MAX; _bn['nose'].outputs[0].default_value = bn * BLUSH_MAX
    _bn['tint'].inputs['Base Color'].default_value = BLUSH_TINT.get(PROPS.get('blushtint', 'pink'), BLUSH_TINT['pink'])
    if COINS is not None:                                            # the coins ride her right hand (in the game: a prop on the hand bone)
        COINS.hide_render = PROPS['coins'] < 0.5; COINS.matrix_world = G[HAND_R] @ REST_WORLD[COINS.name]
    CHAIR.hide_render = not PROPS.get('chair')
    CANDY.hide_render = PROPS.get('candy', 0.0) < 0.5; CANDY.matrix_world = G[HAND_R] @ REST_WORLD['candy']
    WALL.hide_render = not PROPS.get('wall')
    if PROPS.get('chair'): CHAIR.location = (PROPS['chair'][0], 0.0, PROPS['chair'][1] - 0.32)
    for nm, o in BROW.items():                                       # the brows ride the forehead's own shape (in the game: brow bones, drawn with a depth bias)
        sd = 1 if nm == 'brow_l' else -1; rz, tilt, inw = BROW_STATE[nm]; R0 = BROW_REST[nm]
        cy, cz = sd * 0.0318, 1.0680; ph = math.radians(-tilt if sd > 0 else tilt)
        dy0, dz0 = R0[:, 1] - cy, R0[:, 2] - cz
        y = cy + dy0 * math.cos(ph) - dz0 * math.sin(ph) - sd * inw
        z = cz + dy0 * math.sin(ph) + dz0 * math.cos(ph) + rz
        xs = np.empty(len(R0))
        for i_ in range(len(R0)):
            h = REST_BV.ray_cast(Vector((0.4, y[i_], z[i_])), Vector((-1, 0, 0)))
            xs[i_] = (h[0].x if h[0] is not None else R0[i_, 0]) + BROW_LIFT
        o.data.vertices.foreach_set('co', np.c_[xs, y, z].astype(np.float32).ravel()); o.data.update()
        o.matrix_world = G[HEAD] @ REST_WORLD[o.name]
    for o, nm in ((IRIS_L, 'eye_l'), (IRIS_R, 'eye_r')):           # the iris rides the face's own shape (in the game: drawn over the eye, under the rim and lids)
        if o is None: continue
        dy, dz, sc = EYE_STATE[nm]; R0 = IRIS_REST[o.name]; c = EYE_C[nm]
        y = c.y + (R0[:, 1] - c.y) * sc + dy; z = c.z + (R0[:, 2] - c.z) * sc + dz
        xs = np.empty(len(R0))
        for i_ in range(len(R0)):
            h = REST_BV.ray_cast(Vector((0.4, y[i_], z[i_])), Vector((-1, 0, 0)))
            xs[i_] = (h[0].x if h[0] is not None else R0[i_, 0]) + eyes_move.IRIS_LIFT
        o.data.vertices.foreach_set('co', np.c_[xs, y, z].astype(np.float32).ravel()); o.data.update()
        o.matrix_world = G[HEAD] @ REST_WORLD[o.name]
    if LIDS:                                                     # blink: open -> half -> closed -> half -> open (in the game: lid pieces switched on by bone scale)
        LIDS.hide_render = blink <= 0.75
        LIDS.matrix_world = G[NEW['blink']] @ REST_WORLD[LIDS.name]
    LID_HALF.hide_render = not (0.25 < blink <= 0.75); LID_HALF.matrix_world = G[HEAD] @ REST_WORLD[LID_HALF.name]
    LID_LOW.hide_render = not (low > 0.5 and blink <= 0.75); LID_LOW.matrix_world = G[HEAD] @ REST_WORLD[LID_LOW.name]
    if CANDLE: CANDLE.matrix_world = G[NEW['lantern']] @ REST_WORLD[CANDLE.name]

OUTWARD = float(os.environ.get('OUTWARD', '0.70'))
EYE_STATE = {'eye_l': (0.0, 0.0, 1.0), 'eye_r': (0.0, 0.0, 1.0)}
def eye_local(dy, dz, nm='eye_l', sc=1.0):
    """the eye bone slides the iris across the eye by (dy, dz), following the face's slant and hollow;
    sc shrinks the iris about its own centre (wide-eyed surprise)"""
    x0, a, b, c = EYE_FIT[nm]
    side = 1 if nm == 'eye_l' else -1
    if dy * side > 0: dy *= OUTWARD                                  # toward its outer corner an eye travels less than toward the nose
    EYE_STATE[nm] = (dy, dz, sc)
    return (Vector((a * dy + b * dz + c * dz * dz, dy, dz)), Quaternion(), Vector((sc, sc, sc)))
def blink_local(b):
    """the lids switch on and off (no squashing): 0 open, 0.5 half, 1 closed"""
    return (Vector(), Quaternion(), Vector((1.0, 1.0, 1.0)))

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
    local[NEW['eye_l']] = eye_local(*look, nm='eye_l'); local[NEW['eye_r']] = eye_local(*look, nm='eye_r')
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
