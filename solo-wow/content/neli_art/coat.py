# Neli's night coat: a long black hooded robe, open down the front, wide flared sleeves,
# the hood lying down on her back and lined in purple (no crest)
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def _sm(a, n=2, k=1, wrap=False):
    L = len(a)
    for _ in range(n):
        if wrap: a = [sum(a[(i + d) % L] for d in range(-k, k + 1)) / (2 * k + 1) for i in range(L)]
        else: a = [sum(a[max(0, min(L - 1, i + d))] for d in range(-k, k + 1)) / (2 * k + 1) for i in range(L)]
    return a

def _grid(verts, faces, mi, uvs, mat, P, flip=False, uscale=1.0, vscale=1.0):
    """P[a][b] -> quads; uv u along a, v along b"""
    NA, NB = len(P), len(P[0]); base = len(verts)
    for row in P:
        for p in row: verts.append(tuple(p))
    for a in range(NA - 1):
        for b in range(NB - 1):
            i0 = base + a * NB + b; i1 = i0 + NB
            q = [i0, i1, i1 + 1, i0 + 1]
            uv = [(a / (NA - 1) * uscale, b / (NB - 1) * vscale), ((a + 1) / (NA - 1) * uscale, b / (NB - 1) * vscale),
                  ((a + 1) / (NA - 1) * uscale, (b + 1) / (NB - 1) * vscale), (a / (NA - 1) * uscale, (b + 1) / (NB - 1) * vscale)]
            if flip: q = q[::-1]; uv = uv[::-1]
            faces.append(q); mi.append(mat); uvs[len(faces) - 1] = uv

SHOULDER = 0.165
SLV = 0.038
ARMS = {1: ((-0.027, 0.125, 0.886), (-0.043, 0.166, 0.726), (-0.039, 0.202, 0.575)),     # shoulder, elbow, wrist joints
        -1: ((-0.027, -0.125, 0.886), (-0.05, -0.168, 0.727), (-0.039, -0.2, 0.575))}

def is_sleeve(c):
    return abs(c[1]) > 0.105 and c[2] > 0.70

def build(verts, faces, mi, uvs, COAT, HOOD, LINING, HAIR=4, hair_from=0, ribbon=15, legs=(2,),
          z_top=0.885, z_bot=0.115, off=0.011, NA=64, NZ=52, hem_extra=0.05, hood=False, fitted=True, SLEEVE=None):
    cen = lambda f: [sum(verts[i][a] for i in f) / len(f) for a in range(3)]
    faces0, mi0 = list(faces), list(mi)          # what she had on, for fitting the coat before it is taken off
    armpts = {1: [], -1: []}
    for f, m in zip(faces, mi):                   # the dress's puffed sleeves are hidden inside the coat's: drop them
        if m == 9 and is_sleeve(cen(f)):
            pass
    DRESS = (5, 6, 7, 8, 9, 10, 11) if fitted else (5, 6, 7, 8, 10, 11)   # no clothes under the coat: it fits her body
    keep = [k_ for k_, (f, m) in enumerate(zip(faces, mi)) if not ((m == 9 and is_sleeve(cen(f))) or m in DRESS
                                                                  or (m in legs and m != 2 and cen(f)[2] > 0.28))]   # the legs only need to reach up under the hem
    remap = {}
    for k_ in keep: remap[k_] = len(remap)
    faces[:] = [faces[k_] for k_ in keep]; mi[:] = [mi[k_] for k_ in keep]
    nu = {remap[k_]: v for k_, v in uvs.items() if k_ in remap}; uvs.clear(); uvs.update(nu)
    hair_from = sum(1 for k_ in keep if k_ < hair_from)
    torso = [f for f, m in zip(faces0, mi0) if m in legs or (m == 9 and not is_sleeve(cen(f))) or (m == 1 and cen(f)[2] > 0.835)]
    neckf = [f for f, m in zip(faces0, mi0) if m == 3]
    bnk = BVHTree.FromPolygons(verts, neckf) if neckf else None
    bv = BVHTree.FromPolygons(verts, torso)
    def ray_r(th, z):
        d = Vector((math.cos(th), math.sin(th), 0)); h = bv.ray_cast(Vector((0, 0, z)) + d * 0.7, -d)
        return (Vector((h[0][0], h[0][1], 0))).length if h[0] is not None else None
    def gap(z):                                   # half-angle of the open front
        if z > 9: return 0.0
        return 0.0                                                                      # closed all the way down (the two edges are welded below)
    # ---- the body of the coat
    zs = [z_top + (z_bot - z_top) * j / NZ for j in range(NZ + 1)]
    R = []                                        # R[j][a]
    for j, z in enumerate(zs):
        g = gap(z); row = []
        for a in range(NA + 1):
            th = g + (2 * math.pi - 2 * g) * a / NA
            r = ray_r(th, z)
            r = (r if r is not None else 0.0) + off
            w = max(0.0, min(1.0, (z - 0.80) / 0.06)); w = w * w * (3 - 2 * w)
            r = max(r, SHOULDER * w * abs(math.sin(th)) ** 3)       # wide enough over the shoulders to cover the tops of the sleeves
            row.append((th, r))
        R.append(row)
    for j in range(1, NZ + 1):                    # a coat hangs: it never tucks back in below the shoulders
        for a in range(NA + 1):
            th, r = R[j][a]
            if zs[j] < 0.84: r = max(r, R[j - 1][a][1] + 0.0015)
            R[j][a] = (th, r)
    jc = min(range(NZ + 1), key=lambda j: abs(zs[j] - (0.70 if fitted else 0.80)))
    for a in range(NA + 1):                       # an A-line robe: a straight line from the chest to the hem
        rc = R[jc][a][1]
        need = max(max(R[j][a][1] for j in range(NZ - 4, NZ + 1)), rc + hem_extra)
        for j in range(jc, NZ + 1):
            t = (j - jc) / (NZ - jc)
            R[j] = R[j][:a] + [(R[j][a][0], rc + (need - rc) * t)] + R[j][a + 1:]
    for j in range(NZ + 1):
        rr = _sm([r for _, r in R[j]], 3, 2)
        R[j] = [(th, r) for (th, _), r in zip(R[j], rr)]
    for a in range(NA + 1):
        col = _sm([R[j][a][1] for j in range(NZ + 1)], 2, 1)
        for j in range(NZ + 1): R[j][a] = (R[j][a][0], col[j])
    P = [[Vector((math.cos(R[j][a][0]) * R[j][a][1], math.sin(R[j][a][0]) * R[j][a][1], zs[j])) for j in range(NZ + 1)] for a in range(NA + 1)]
    body_P = P
    RN = []                                       # the collar sits snug round her neck
    for a in range(NA + 1):
        th = R[0][a][0]; d = Vector((math.cos(th), math.sin(th), 0))
        h = bnk.ray_cast(Vector((0, 0, 0.918)) + d * 0.5, -d) if bnk else (None,)
        RN.append((Vector((h[0][0], h[0][1], 0)).length + 0.007) if h[0] is not None else 0.07)
    RN = _sm(RN, 3, 2, wrap=True)
    Y = []
    for a in range(NA + 1):
        th, r = R[0][a]; col = []
        sd = abs(math.sin(th))                     # 1 at the shoulders, 0 front and back
        for b in range(9):
            t = b / 8
            rn = RN[a] + (r - RN[a]) * t
            zn = 0.918 + (z_top - 0.918) * t + (0.006 + 0.012 * sd) * math.sin(t * math.pi)   # rounded over the shoulder
            col.append(Vector((math.cos(th) * rn, math.sin(th) * rn, zn)))
        Y.append(col)
    # one surface from the collar over the shoulders and down to the hem, with the shoulder edge rounded off
    G = [list(Y[a]) + list(P[a][1:]) for a in range(NA + 1)]
    ny = len(Y[0]); lo, hi = ny - 5, ny + 7
    for _ in range(14):
        G2 = [list(c) for c in G]
        for a in range(NA + 1):
            for k_ in range(lo, hi):
                nb = [G[a][k_ - 1], G[a][k_ + 1]]
                if 0 < a < NA: nb += [G[a - 1][k_], G[a + 1][k_]]
                avg = sum(nb, Vector((0, 0, 0))) / len(nb)
                G2[a][k_] = G[a][k_] * 0.4 + avg * 0.6
        G = G2
    G[NA] = [v.copy() for v in G[0]]              # the front closes: its two edges are one seam (merged with the doubles), never a see-through slit
    _grid(verts, faces, mi, uvs, COAT, G, flip=True)
    # tuck the dress's shoulders and the tops of the arms under the cap
    r0 = {}
    for a in range(NA + 1): r0[a] = R[0][a][1]
    tuck = {i for f, m in zip(faces, mi) if m in (9, 1) for i in f}
    for i in tuck:
        x, y, z = verts[i]
        if z < 0.84: continue
        th = math.atan2(y, x) % (2 * math.pi); rv = math.hypot(x, y)
        g = gap(z_top)
        a = int(round((th - g) / (2 * math.pi - 2 * g) * NA)) if g <= th <= 2 * math.pi - g else 0
        a = max(0, min(NA, a)); R0 = r0[a]
        if rv < 0.07: continue
        t = min(1.0, (rv - 0.07) / max(R0 - 0.07, 1e-3))
        sd = abs(math.sin(th))
        zy = 0.918 + (z_top - 0.918) * t + (0.006 + 0.012 * sd) * math.sin(t * math.pi)
        if t >= 1.0: zy = z_top - (rv - R0) * 1.5
        if z > zy - 0.007: verts[i] = (x, y, zy - 0.007)
    # purple facings turned back along the front edges, from the hood down to the chest
    for a, sgn in (() if fitted else ((0, 1), (NA, -1))):
        strip = []
        for j, z in enumerate(zs):
            if z < 0.825: break
            p = body_P[a][j]
            w = 0.028 * max(0.0, min(1.0, (z - 0.825) / 0.05)) ** 0.8
            th = R[j][a][0] + sgn * (w / max(R[j][a][1], 1e-3))
            q = Vector((math.cos(th) * (R[j][a][1] + 0.0015), math.sin(th) * (R[j][a][1] + 0.0015), z))
            strip.append([p * 1.0 + Vector((0, 0, 0)), q])
        if len(strip) > 1:
            Q = [[strip[j][0] + (strip[j][0] - Vector((0, 0, strip[j][0].z))).normalized() * 0.0015, strip[j][1]] for j in range(len(strip))]
            Q = [list(x) for x in zip(*Q)]
            _grid(verts, faces, mi, uvs, LINING, Q, flip=(sgn < 0))
    # ---- sleeves: wide bells over each arm
    armf = [f for f, m in zip(faces, mi) if m == 1]
    for side in (1, -1):
        pts = [verts[i] for f in armf for i in f if verts[i][1] * side > 0.07] + armpts[side]
        if not pts: continue
        if fitted:                                # straight down the arm, shoulder - elbow - wrist
            sh, el, wr = (Vector(v) for v in ARMS[side])
            sh = sh + Vector((0, -side * 0.012, -0.018)); wr = wr + (wr - el).normalized() * 0.01   # tucked under the coat's shoulder
            NB = 24; NS = 20; ring = []
            L1 = (el - sh).length; L2 = (wr - el).length
            tg0 = (el - sh).normalized(); ax = Vector((1, 0, 0)); v1 = (ax - tg0 * ax.dot(tg0)).normalized(); v2 = tg0.cross(v1)
            for kk in range(6):                       # a rounded top, so the sleeve closes into the shoulder
                ph = kk / 6 * math.pi / 2
                c = sh - tg0 * (SLV * math.cos(ph)); r = SLV * math.sin(ph) + 1e-4
                ring.append([c + (v1 * math.cos(s_ / NS * 2 * math.pi) + v2 * math.sin(s_ / NS * 2 * math.pi)) * r for s_ in range(NS + 1)])
            for b in range(NB + 1):
                t = b / NB; d_ = t * (L1 + L2)
                c = sh + (el - sh) * (d_ / L1) if d_ <= L1 else el + (wr - el) * ((d_ - L1) / L2)
                tg = (el - sh).normalized() if d_ <= L1 else (wr - el).normalized()
                if abs(d_ - L1) < 0.03:                # bend smoothly at the elbow
                    u_ = (d_ - L1 + 0.03) / 0.06; tg = ((el - sh).normalized() * (1 - u_) + (wr - el).normalized() * u_).normalized()
                ax = Vector((1, 0, 0)); u1 = (ax - tg * ax.dot(tg)).normalized(); u2 = tg.cross(u1)
                r = SLV + 0.026 * t ** 2.4
                rr = []
                for s_ in range(NS + 1):
                    a = s_ / NS * 2 * math.pi
                    rr.append(c + (u1 * math.cos(a) + u2 * math.sin(a)) * r)
                ring.append(rr)
            P2 = [[ring[b][s_] for b in range(len(ring))] for s_ in range(NS + 1)]
            _grid(verts, faces, mi, uvs, COAT if SLEEVE is None else SLEEVE, P2, flip=False)   # its own slot (same cloth) so the rig knows it's a sleeve
            continue
        zmin = min(p[2] for p in pts)
        z0, z1 = (0.865 if fitted else 0.885), zmin + 0.075   # from the shoulder to the wrist
        NB = 22; cs, ra = [], []
        for b in range(NB + 1):
            z = z0 + (z1 - z0) * b / NB
            bin_ = [p for p in pts if abs(p[2] - z) < 0.025]
            if not bin_: bin_ = pts
            cx = sum(p[0] for p in bin_) / len(bin_); cy = sum(p[1] for p in bin_) / len(bin_)
            cs.append([cx, cy, z]); ra.append(max(math.hypot(p[0] - cx, p[1] - cy) for p in bin_))
        cxs = _sm([c[0] for c in cs], 3, 2); cys = _sm([c[1] for c in cs], 3, 2)
        RA = _sm(ra, 4, 2)
        NS = 20; ring = []
        for b in range(NB + 1):
            t = b / NB
            k = min(1.0, t / 0.22); k = k * k * (3 - 2 * k)
            r = 0.022 + (0.052 - 0.022) * k + 0.026 * t ** 1.5          # narrow where it joins the shoulder, a wide bell at the wrist
            if fitted: r = SLV + 0.024 * t ** 2.2                         # close to the arm, opening a little at the wrist
            c = Vector((cxs[b] * k, (side * 0.115) * (1 - k) + (cys[b] + side * 0.004 * t) * k, cs[b][2] + 0.012 * (1 - k))) if not fitted else Vector((cxs[b], cys[b], cs[b][2]))
            rr = []
            for s in range(NS + 1):
                a = s / NS * 2 * math.pi
                d = Vector((math.cos(a), math.sin(a), 0))
                drop = 0.025 * t ** 3 * (0.5 - 0.5 * math.cos(a))        # the sleeve hangs lower at the back
                rr.append(c + d * r * (1.0 + 0.08 * t * (0.5 + 0.5 * math.cos(a + math.pi))) - Vector((0, 0, drop)))
            ring.append(rr)
        P2 = [[ring[b][s] for b in range(NB + 1)] for s in range(NS + 1)]
        _grid(verts, faces, mi, uvs, COAT, P2, flip=True)
    # ---- the hood, lying down on her back, rim opening upward, lined in purple
    TH = math.radians(98); NH, NV = 34, 14
    if not hood: NH = 0
    if hood:
        Ph = []
        for a in range(NH + 1):
            s = a / NH * 2 - 1                       # -1 .. 1 round the back
            th = math.pi + s * TH
            e = abs(s)
            dirv = Vector((math.cos(th), math.sin(th), 0))
            r0 = 0.092 + 0.03 * e                    # rim round the back of the neck, opening up to the front
            z0 = 0.945 - 0.075 * e ** 1.4
            depth = (0.028 * (1 - e ** 2.2))          # how far the hood bag stands out from the back
            L = 0.12 * (1 - 0.6 * e ** 1.5)          # how far down the back it lies
            col = []
            for b in range(NV + 1):
                v = b / NV
                rb = r0 + depth * math.sin(v * math.pi * 0.85) + 0.012 * v
                zb = z0 - L * v
                rc = ray_r(th, zb)
                if rc is not None: rb = max(rb, rc + off + 0.004)
                col.append(dirv * rb + Vector((0, 0, zb)))
            Ph.append(col)
        _grid(verts, faces, mi, uvs, HOOD, Ph, flip=True)
        # the lining rolled over the rim
        rim = []
        for a in range(NH + 1):
            p0 = Ph[a][0]; p1 = Ph[a][1]
            dd = (p0 - Vector((0, 0, p0.z))).normalized()
            rim.append([p0, p0 + dd * 0.014 - Vector((0, 0, 0.032))])
        _grid(verts, faces, mi, uvs, LINING, rim, flip=True)
    # ---- the loose hair lies over the coat and hood, not through them
    cf = [f for f, m in zip(faces, mi) if m in (COAT, HOOD, LINING)]
    bc = BVHTree.FromPolygons(verts, cf)
    hv = {i for k_, (f, m) in enumerate(zip(faces, mi)) if (m == HAIR and k_ >= hair_from) or m == ribbon for i in f}
    rv = {i for f, m in zip(faces, mi) if m == ribbon for i in f}
    hair_bv = None
    for i in hv - rv:
        x, y, z = verts[i]
        if x > 0.0 or z > 0.95: continue
        h = bc.ray_cast(Vector((-0.7, y, z)), Vector((1, 0, 0)))
        if h[0] is not None and x > h[0][0] - 0.006:
            verts[i] = (h[0][0] - 0.006, y, z)
    hf = [f for k_, (f, m) in enumerate(zip(faces, mi)) if m == HAIR and k_ >= hair_from]
    hb = BVHTree.FromPolygons(verts, hf + cf)
    for i in rv:                                  # the ribbon tails lie on top of the hair
        x, y, z = verts[i]
        if x > 0.0 or z > 0.97: continue
        h = hb.ray_cast(Vector((-0.7, y, z)), Vector((1, 0, 0)))
        if h[0] is not None and x > h[0][0] - 0.004:
            verts[i] = (h[0][0] - 0.004, y, z)
