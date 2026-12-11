"""Valemont Manor, round 2 (2026-12-10): works on the INSTALLED files (patch-V contents + the four server height tiles).
  - passages: their checkered floors + gold-edged runners faced down (invisible in game: you saw the grass through them) ->
    turned face-up; the tower passage's last few sections were folded back (its walls crossed the passage and closed it
    off at the tower) -> those faces removed;
  - the hall's wall piers left standing in the middle of the three hall-side doorways (the 'stud' in front of each
    door) removed, and the same pier behind the front entrance's iron doors;
  - passage doors (MonestaryBossDoor, a pointed double door): the doorways were cut for the front door's square iron door, so
    the door stuck into the jambs at the bottom and left gaps over its shoulders -> jambs moved out to fit it and the wall
    filled in around its pointed top (front, back and the reveal); every door centred in its doorway;
  - the main house (GHB) +8.62 and Neli's wing (GHA) +7.65 out of the ground (elevation.py's numbers): the two passages
    become galleries that climb from the hall door to the raised doors (rigid lift along the passage, so walls, windows
    and floor keep their shapes); stone footings fill in under every wall that left the ground;
  - under Neli's wing's overhang: a stone storage room closing in the open space, with a plank floor and an open
    doorway (its plank door standing open inside); manor_extras.py furnishes it;
  - doodads, terrain holes, server heights, Neli/bed/doors via elevation.py.
python3 manor_v2.py <in_dir> <out_dir>"""
import sys, os, json, math, shutil, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import elevation as EL, wmo_geom as G, entrance as E
from matplotlib.path import Path
CX, CY = E.CX, E.CY
DIRW = EL.DIRW
Z0 = 70.25                                   # passage floor / door frame base
STONE = 8; WALL = 71; TIMBER = 68           # group 0 materials: DUSKWOOD_STONEBASE, STRMWND_WALL_02, STRMWND_SUPPORTS_01
# (STONE = 8: STRMWND_WALL_04, the light block stone of the houses' bases, so every footing matches them)
GHA_STONE = 35; GHA_TIMBER = 30              # group 2: STRMWND_WALL_04 (its stone base), STRMWND_SUPPORTS_01
STORE_FLOOR = 70.04; STORE_FLOOR_MAT = 28     # the storage room's plank floor, level with the wing's ground floor (INT_FLOOR_02)
DOOR_W, DOOR_H = 2.8, 4.3                    # its doorway
GROUND = 69.3                                # footings go down to here (terrain 69.7-70.0 around the buildings)
BR_C = np.array([0.49573, 0.36049])          # BlackRockIronDoor01's centre (x, y): the passage doors were offset by it
MON = np.load(os.path.join(HERE, 'data', 'monastery_door.npz')) if os.path.exists(os.path.join(HERE, 'data', 'monastery_door.npz')) else None
# the positions BEFORE this script (doors.json/coords.json are its output once installed, so it must not read them back)
DOORS_IN = os.path.join(HERE, 'data', 'doors_before_round2.json'); COORDS_IN = os.path.join(HERE, 'data', 'coords_before_round2.json')
DOOR_SCALE = 0.8; JAMB_OLD = 3.83; JAMB_NEW = 4.10; OPEN_TOP = 8.86; FRAME_T = 0.3

# ------------------------------------------------------------------ passages
def centerlines(g):
    """each passage's centre line from its roof ridge (z 83.95), hall end first"""
    P, M = g.faces(); V = P[M == 70].reshape(-1, 3); V = V[V[:, 2] > 83.9]
    def clean(pts, key, rev=False):
        u = np.unique(pts[:, :2].round(2), axis=0); u = u[np.argsort(u[:, key])]
        return u[::-1] if rev else u
    B = clean(V[(V[:, 0] > 27.9) & (np.abs(V[:, 1]) < 20)], 0)
    A = clean(V[(V[:, 1] < -27.9) & (V[:, 1] > -80) & (np.abs(V[:, 0]) < 25)], 1, rev=True)
    T = np.array([[0.0, 28.0], [0.0, 45.1]])
    return {1: B, 2: A, 3: T}

def project(pl, pts):
    """arc length along polyline pl of each point's nearest point, and the distance to it"""
    a = pl[:-1]; b = pl[1:]; ab = b - a; L2 = (ab ** 2).sum(1); cum = np.r_[0, np.cumsum(np.sqrt(L2))]
    t = np.clip(((pts[:, None, :] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
    q = a[None] + t[..., None] * ab[None]; d = np.linalg.norm(pts[:, None, :] - q, axis=2); k = d.argmin(1)
    return cum[k] + t[np.arange(len(pts)), k] * np.sqrt(L2[k]), d[np.arange(len(pts)), k]

def flip_floors(g):
    """the passages' floor pieces (checker 14, runner 72, gold edge 73) face down: turn them face-up"""
    P, M = g.faces(); c = P.mean(1); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nz = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9)
    hall = (np.abs(c[:, 0]) < 28.6) & (np.abs(c[:, 1]) < 28.6)
    m = np.isin(M, (14, 72, 73)) & (nz < -0.8) & (c[:, 2] < 71) & ~hall
    g.movi[m] = g.movi[m][:, ::-1]; g.monr[np.unique(g.movi[m].ravel())] = (0, 0, 1)
    return int(m.sum())

def unfold_tower(g):
    """the tower passage's sweep folds back after y 45.1 (rings 45.01, 44.68 mirrored): drop the faces made of those rings"""
    P, M = g.faces(); y = P[:, :, 1].round(2); x = P[:, :, 0]
    fold = np.isin(y, (45.01, 44.68)); allin = np.isin(y, (45.1, 45.01, 44.68)).all(1)
    m = fold.any(1) & allin & (np.abs(x).max(1) < 8)
    g.remove(m); return int(m.sum())

# ------------------------------------------------------------------ doors
def door_frames():
    """the six passage doors: frame centre (local xy), frame angle a (thickness axis), door yaw"""
    out = []
    for d in json.load(open(DOORS_IN)):
        if d['entry'] != 191511: continue
        a = d['yaw'] - math.pi; R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        c = np.array([d['x'] - CX, d['y'] - CY]) - R @ (DOOR_SCALE * BR_C)
        out.append(dict(name=d['name'], c=c, a=a, yaw=d['yaw'], z=d['z']))
    return out

def to_local(f, V):
    t = np.array([math.cos(f['a']), math.sin(f['a'])]); n = np.array([-t[1], t[0]]); d = V[:, :2] - f['c']
    return d @ t, d @ n, V[:, 2] - Z0
def to_world(f, xl, u, w):
    t = np.array([math.cos(f['a']), math.sin(f['a'])]); n = np.array([-t[1], t[0]])
    xy = f['c'][None] + np.outer(xl, t) + np.outer(u, n); return np.c_[xy, np.asarray(w) + Z0]

def door_outline():
    """the passage door's silhouette (lateral u, height w) at its game scale: convex hull of the model"""
    from scipy.spatial import ConvexHull
    V = MON['V'] * DOOR_SCALE; pts = V[:, 1:3]; h = ConvexHull(pts); H = pts[h.vertices]
    return H                                                       # scipy: counter-clockwise

def ear_clip(poly):
    """simple polygon (ccw) -> triangles (index triples)"""
    idx = list(range(len(poly))); tris = []
    def area(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    def inside(p, a, b, c):
        return area(a, b, p) >= -1e-12 and area(b, c, p) >= -1e-12 and area(c, a, p) >= -1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; done = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if area(a, b, c) <= 1e-10: continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            tris.append((i0, i1, i2)); idx.pop(k); done = True; break
        if not done: break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def fit_doorways(g, frames):
    """jambs out to the door's width; the wall filled in round its pointed top, both faces and the reveal"""
    H = door_outline(); Hx = H.copy()
    c = Hx.mean(0); Hx = c + (Hx - c) * 1.0; Hx[:, 0] *= (JAMB_NEW - 0.005) / np.abs(Hx[:, 0]).max()   # bottom corners onto the jambs
    Hx[:, 1] = np.clip(Hx[:, 1], 0, None) + np.where(Hx[:, 1] > 0.5, 0.04, 0.0)
    moved = 0; added = 0
    # the U-shaped wall piece: rectangle top corners + the door's outline (left side up, over the top, down the right side)
    top = Hx[Hx[:, 1] > 0.05]                                       # outline points above the floor, ccw from bottom-left? sort along the outline
    ang = np.arctan2(top[:, 1] - 0.0, top[:, 0]); top = top[np.argsort(-ang)]   # from the left (angle pi) to the right (angle 0)
    top = top[np.r_[True, np.linalg.norm(np.diff(top, axis=0), axis=1) > 1e-3]]       # the hull repeats a corner: drop repeats
    ring = [(-JAMB_NEW, 0.0)] + [tuple(p) for p in top] + [(JAMB_NEW, 0.0), (JAMB_NEW, OPEN_TOP), (-JAMB_NEW, OPEN_TOP)]
    ring = np.array(ring)
    # orientation: make it clockwise-consistent for ear clipping (ccw)
    sa = 0.5 * np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1])
    if sa < 0: ring = ring[::-1]
    tris = np.array(ear_clip(ring))
    for f in frames:
        xl, u, w = to_local(f, g.movt)
        m = (np.abs(xl) < FRAME_T + 0.02) & (np.abs(np.abs(u) - JAMB_OLD) < 0.02) & (w > -0.2) & (w < OPEN_TOP + 0.5)
        if m.sum() == 0: print('   ! no jamb vertices found for', f['name'])
        g.movt[m, :2] = to_world(f, xl[m], np.sign(u[m]) * JAMB_NEW, w[m])[:, :2]; moved += int(m.sum())
        # faces: both sides (x = +-FRAME_T), outward normals
        for side in (-1, 1):
            V = to_world(f, np.full(len(ring), side * FRAME_T), ring[:, 0], ring[:, 1])
            F = tris if side > 0 else tris[:, ::-1]
            # orient so the normal points to +side along the thickness axis
            P = V[F]; nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, :2] @ np.array([math.cos(f['a']), math.sin(f['a'])])
            if (nn * side < 0).mean() > 0.5: F = F[:, ::-1]
            UV = np.c_[ring[:, 0] / 5.0, -ring[:, 1] / 5.0]
            g.add(V, F, WALL, UV=UV); added += len(F)
        # the reveal along the outline (faces toward the opening)
        o = np.r_[[[-JAMB_NEW, 0.0]], top, [[JAMB_NEW, 0.0]]]
        Vs = []; Fs = []; UVs = []
        for k in range(len(o) - 1):
            p0, p1 = o[k], o[k + 1]; b = len(Vs)
            for (pu, pw) in (p0, p1):
                for xs in (-FRAME_T, FRAME_T): Vs.append(to_world(f, [xs], [pu], [pw])[0]); UVs.append((xs, pw / 5.0))
            Fs += [(b, b + 2, b + 1), (b + 1, b + 2, b + 3)]
        Vs = np.array(Vs); Fs = np.array(Fs)
        # point the reveal at the door's centre line (u = 0, w = 3.5)
        P = Vs[Fs]; nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); cen = P.mean(1)
        tgt = to_world(f, [0.0], [0.0], [3.5])[0]; flip = ((tgt[None] - cen) * nn).sum(1) < 0
        Fs[flip] = Fs[flip][:, ::-1]
        g.add(Vs, Fs, WALL, UV=np.array(UVs)); added += len(Fs)
    return moved, added

def remove_posts(g, frames):
    """the hall's wall pier left standing in the middle of each hall-side doorway (a 1.8 yd post in front of the door)"""
    P, M = g.faces(); n = 0
    for f in frames:
        xl, u, w = to_local(f, P.reshape(-1, 3)); xl = xl.reshape(-1, 3); u = u.reshape(-1, 3); w = w.reshape(-1, 3)
        m = (M == 79) & (np.abs(u).max(1) < 1.1) & (np.abs(xl).max(1) < 4.6) & (xl.max(1) < 0.5) & (w.max(1) > 1.0) & (w.min(1) < 7.5)
        g.remove(m); n += int(m.sum())
    # and the same pier in the middle of the front entrance (behind the iron front doors, hall side): x -28.9..-27.1
    d = next(d for d in json.load(open(DOORS_IN)) if d['entry'] == 191510)
    fx, fy = d['x'] - CX, d['y'] - CY
    m = (M == 79) & (np.abs(P[:, :, 1] - fy).max(1) < 1.3) & (P[:, :, 0].min(1) > fx - 0.2) & (P[:, :, 0].max(1) < fx + 2.2) \
        & (P[:, :, 2].max(1) > 72) & (P[:, :, 2].min(1) < 77)
    g.remove(m); n += int(m.sum())
    return n

# ------------------------------------------------------------------ the lift
class Shapes2(EL.Shapes):
    """elevation.Shapes with the passages lifted rigidly along their length: a ramp from just past the hall door to just
    short of the building door (so both door frames stay square), full lift from there into the building"""
    def __init__(self, wdir, CL, frames):
        super().__init__(wdir); self.CL = CL; self.ramp = {}
        for gi in (1, 2):
            pl = CL[gi]; hall_f = min(frames, key=lambda f: np.linalg.norm(f['c'] - self.door[gi][0]))
            bld_f = min(frames, key=lambda f: np.linalg.norm(f['c'] - self.door[gi][1]))
            a0 = project(pl, hall_f['c'][None])[0][0] + 1.2; a1 = project(pl, bld_f['c'][None])[0][0] - 1.2
            # the climb must be over before the passage reaches the raised building's body (its stone base stands under
            # the passage's far end): the first point where the building, raised, rises into the passage
            b, off, sub = EL.read_group(os.path.join(wdir, 'ValemontManor_%03d.wmo' % gi)); Vb = EL.arr(b, sub, 'MOVT', '<f4', 3).astype(float)
            Vb[:, 2] += EL.CORR[gi]['dz']; arc, dist = project(pl, Vb[:, :2]); hit = (dist < 5.2) & (Vb[:, 2] > Z0 + 0.4) & (arc > a0)
            if hit.any(): a1 = min(a1, float(arc[hit].min()) - 1.5)
            self.ramp[gi] = (a0, a1); self.door_arc = getattr(self, 'door_arc', {}); self.door_arc[gi] = project(pl, bld_f['c'][None])[0][0]; print('   passage %d: ramp from arc %.1f to %.1f (length %.1f, rise %.2f, about %.0f deg)' % (gi, a0, a1, a1 - a0, EL.CORR[gi]['dz'], math.degrees(math.atan(EL.CORR[gi]['dz'] / (a1 - a0)))))
    def ramp_s(self, gi, arc):
        a0, a1 = self.ramp[gi]; s = np.clip((arc - a0) / (a1 - a0), 0, 1); return 0.8 * s + 0.2 * s * s * (3 - 2 * s)   # an even climb, eased at the ends
    def lift(self, x, y, z=None, facade=False):
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
        z = np.full(len(x), 70.3) if z is None else np.atleast_1d(np.asarray(z, float)); pts = np.c_[x, y]
        out = np.zeros(len(x)); done = np.zeros(len(x), bool)
        hall = (np.abs(x) < 29.2) & (np.abs(y) < 29.2)
        # the passages first: within 8.5 of the centre line, between the hall and the building's end of it
        for gi in (1, 2):
            arc, dist = project(self.CL[gi], pts); band = (dist < 8.5) & ~hall & ~done & (z > 68.5)
            out = np.where(band, EL.CORR[gi]['dz'] * self.ramp_s(gi, arc), out); done |= band
        for gi in (1, 2):
            dz = EL.CORR[gi]['dz']; inh = self.hull[gi].contains_points(pts, radius=1e-6); cand = np.where(inh & ~done)[0]
            if len(cand):
                f = self.on_floor(gi, x[cand], y[cand], z[cand]); out[cand[f]] = dz; done[cand[f]] = True
        for gi in (1, 2):
            low = (z < 69.6) & ~done & ~hall & (self.hull[gi].contains_points(pts, radius=3.0) | self.hull[gi].contains_points(pts, radius=-3.0))
            out = np.where(low, EL.CORR[gi]['dz'], out); done |= low
        if facade:
            for gi in (1, 2):
                near = (self.hull[gi].contains_points(pts, radius=2.5) | self.hull[gi].contains_points(pts, radius=-2.5)) & (z > 69.6) & ~done & ~hall
                out = np.where(near, EL.CORR[gi]['dz'], out); done |= near
        return out

# ------------------------------------------------------------------ footings
def footings(g, V0, dz, material, ground=GROUND, min_lift=0.25, foot=70.7, region=None):
    """stone under every wall whose foot left the ground: each wall face's bottom edge (originally at or below `foot`, now
    raised by >= min_lift) extruded down to `ground`, facing the same way as the wall"""
    F = g.movi; P0 = V0[F]; n = np.cross(P0[:, 1] - P0[:, 0], P0[:, 2] - P0[:, 0]); A = np.linalg.norm(n, axis=1)
    nz = n[:, 2] / (A + 1e-9); wall = (np.abs(nz) < 0.35) & (A > 1e-6) & np.array([len(set(f)) == 3 for f in F])
    if region is not None: wall &= region
    seen = set(); Vs = []; Fs = []; UVs = []
    for i in np.where(wall)[0]:
        f = F[i]; nh = n[i, :2] / (np.linalg.norm(n[i, :2]) + 1e-9)
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            if V0[a, 2] > foot or V0[b, 2] > foot: continue
            if min(dz[a], dz[b]) < min_lift: continue
            if np.linalg.norm(V0[a, :2] - V0[b, :2]) < 0.05: continue
            key = (tuple(np.round(V0[a, :2], 2)), tuple(np.round(V0[b, :2], 2)), tuple(np.round(nh, 1)))
            if key in seen or (key[1], key[0], key[2]) in seen: continue
            seen.add(key)
            ta = V0[a] + (0, 0, dz[a]); tb = V0[b] + (0, 0, dz[b]); ba = np.r_[V0[a, :2], ground]; bb = np.r_[V0[b, :2], ground]
            base = len(Vs); Vs += [ta, tb, bb, ba]
            e = (V0[b, :2] - V0[a, :2]); L = np.linalg.norm(e); ed = e / L; u0 = V0[a, :2] @ ed
            UVs += [(u0 / 4, -ta[2] / 4), ((u0 + L) / 4, -tb[2] / 4), ((u0 + L) / 4, -ground / 4), (u0 / 4, -ground / 4)]
            q = np.array([(base, base + 1, base + 2), (base, base + 2, base + 3)])
            P = np.array([[Vs[j] for j in t] for t in q]); nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, :2] @ nh
            if (nn < 0).any(): q = q[:, ::-1]
            Fs += [tuple(t) for t in q]
    if not Fs: return 0
    g.add(np.array(Vs), np.array(Fs), material, UV=np.array(UVs)); return len(Fs)

# ------------------------------------------------------------------ Neli's wing: the storage room under the overhang
def storage_room(g2, dz):
    """stone walls round the space under the wing's upper floor (ground to its underside), set just inside the upper
    storey's wall line, a plank floor, and an open doorway in the middle of the longest outer side (timber frame, the
    plank door standing open inside); returns the open parts so the storage can be furnished"""
    from shapely.geometry import MultiPoint, Polygon, LineString
    from shapely.ops import unary_union
    V = g2.movt; F = g2.movi; P = V[F]; live = np.array([len(set(f)) == 3 for f in F])
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(n, axis=1); nz = n[:, 2] / (A + 1e-9)
    floor_up = 70.06 + dz                                           # Neli's floor (upper storey)
    def footprint(z0, z1):
        band = live & (P[:, :, 2].min(1) > z0) & (P[:, :, 2].max(1) < z1) & (A > 1e-4)
        polys = []
        for t in P[band]:
            pg = Polygon(t[:, :2])
            polys.append(pg.buffer(0.05) if pg.is_valid and pg.area > 1e-4 else LineString(t[:, :2]).buffer(0.05))
        U = unary_union(polys).buffer(0.3).buffer(-0.3)
        return Polygon(U.exterior) if U.geom_type == 'Polygon' else unary_union([Polygon(q.exterior) for q in U.geoms])
    upper = footprint(floor_up - 0.6, floor_up + 3.5)                # the upper storey (Neli's floor)
    lower = footprint(70.04 - 0.6, floor_up - 0.7)                   # what already stands on the ground under it
    void = upper.buffer(-0.35, join_style=2).difference(lower.buffer(0.05, join_style=2))
    parts = [void] if void.geom_type == 'Polygon' else list(void.geoms)
    parts = [q for q in parts if q.area > 6.0]
    print('   under the overhang: %d open part(s), %s yd2' % (len(parts), [round(q.area) for q in parts]))
    lb = lower.buffer(0.05, join_style=2).boundary
    edges_out = []
    for q in parts:
        pts_ = np.array(q.simplify(0.2).exterior.coords)[:-1]
        for k in range(len(pts_)):
            a_, b_ = pts_[k], pts_[(k + 1) % len(pts_)]
            mid_ = (a_ + b_) / 2
            from shapely.geometry import Point
            if lb.distance(Point(mid_)) < 0.3: continue              # that side is the lower storey's own wall
            edges_out.append((a_, b_, np.array(q.centroid.coords[0])))
    pts = np.array([e[0] for e in edges_out]) if edges_out else np.zeros((0, 2))
    # the underside of the upper floor: lowest down-facing face over the footprint, or the floor minus 0.6
    under = live & (nz < -0.7) & (P[:, :, 2].mean(1) > floor_up - 2.5) & (P[:, :, 2].mean(1) < floor_up + 0.1)
    top = floor_up - 0.05                                            # up to just under Neli's floor (hidden by its walls)
    # the doorway: in the middle of the longest outer side, 2.8 wide and 4.3 high over the plank floor
    kd = int(np.argmax([np.linalg.norm(b_ - a_) for a_, b_, _ in edges_out])) if edges_out else -1
    Vs = []; Fs = []; UVs = []; per = 0.0; outs = []
    def quad(a, b, z0, z1, o_, u0):
        base = len(Vs); L = np.linalg.norm(b - a)
        Vs.extend([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)])
        UVs.extend([(u0 / 4, -z0 / 4), ((u0 + L) / 4, -z0 / 4), ((u0 + L) / 4, -z1 / 4), (u0 / 4, -z1 / 4)])
        f2 = np.array([(base, base + 1, base + 2), (base, base + 2, base + 3)])
        Pp = np.array(Vs)[f2]; nn = np.cross(Pp[:, 1] - Pp[:, 0], Pp[:, 2] - Pp[:, 0])[:, :2] @ o_
        if (nn < 0).any(): f2 = f2[:, ::-1]
        Fs.extend([tuple(t) for t in f2])
    door = None
    for k, (a, b, cen_) in enumerate(edges_out):
        L = np.linalg.norm(b - a)
        if L < 0.05: outs.append(None); continue
        e_ = (b - a) / L; o_ = np.array([e_[1], -e_[0]])
        if ((a + b) / 2 - cen_) @ o_ < 0: o_ = -o_
        outs.append(o_)
        if k == kd and L > DOOR_W + 2.0:
            mid = (a + b) / 2; l, r = mid - e_ * DOOR_W / 2, mid + e_ * DOOR_W / 2
            quad(a, l, GROUND, top, o_, per); quad(r, b, GROUND, top, o_, per + L / 2 + DOOR_W / 2)
            quad(l, r, GROUND, STORE_FLOOR - 0.02, o_, per + L / 2 - DOOR_W / 2)          # the sill
            quad(l, r, STORE_FLOOR + DOOR_H, top, o_, per + L / 2 - DOOR_W / 2)           # over the door
            door = (mid, e_, o_)
        else:
            quad(a, b, GROUND, top, o_, per)
        per += L
    Vs = np.array(Vs); Fs = np.array(Fs)
    Vo, Fo, UVo = Vs.copy(), Fs.copy(), np.array(UVs)
    g2.add(Vo, Fo, GHA_STONE, UV=UVo)                                 # outside faces
    g2.add(Vo, Fo[:, ::-1], GHA_STONE, UV=UVo)                        # inside faces (it is a room)
    # the plank floor over the room (the bare ground otherwise), and a plank ceiling under the wing's upper floor
    # (closes the seams between the wall tops and the overhang); notches such as the stair's are closed over
    from shapely.ops import triangulate
    room = unary_union([q.buffer(0.3, join_style=2) for q in parts]).buffer(2.5, join_style=2).buffer(-2.5, join_style=2)
    room = room.intersection(upper.buffer(-0.2, join_style=2))
    Vf = []; Ff = []; UVf = []
    for poly in getattr(room, 'geoms', [room]):
        if poly.geom_type != 'Polygon' or poly.area < 0.5: continue
        for t in triangulate(poly):
            if not poly.buffer(0.01).contains(t): continue
            c3 = np.array(t.exterior.coords)[:3]; d1, d2 = c3[1] - c3[0], c3[2] - c3[0]
            if d1[0] * d2[1] - d1[1] * d2[0] < 0: c3 = c3[::-1]
            b0 = len(Vf)
            for x_, y_ in c3: Vf.append((x_, y_, STORE_FLOOR)); UVf.append((x_ / 3.0, y_ / 3.0))
            Ff.append((b0, b0 + 1, b0 + 2))
    if Ff:
        Vf = np.array(Vf); Ff = np.array(Ff); UVf = np.array(UVf)
        g2.add(Vf, Ff, STORE_FLOOR_MAT, UV=UVf, flags=0x20, N=np.tile([0.0, 0.0, 1.0], (len(Vf), 1)))
        Vc = Vf.copy(); Vc[:, 2] = top - 0.02
        g2.add(Vc, Ff[:, ::-1], STORE_FLOOR_MAT, UV=UVf, flags=0x24, N=np.tile([0.0, 0.0, -1.0], (len(Vc), 1)))
    if door is None:
        return len(edges_out), top, float(sum(q.area for q in parts)), None, parts
    mid, e, out = door
    Vd = []; Fd = []; UVd = []
    def panel(p0, p1, z0, z1, facing):
        bb = len(Vd)
        for (pp, zz) in ((p0, z0), (p1, z0), (p1, z1), (p0, z1)):
            Vd.append((pp[0], pp[1], zz)); UVd.append((np.linalg.norm(pp - p0) / 2.6, -(zz - z0) / 4.2))
        f2 = np.array([(bb, bb + 1, bb + 2), (bb, bb + 2, bb + 3)])
        Pp = np.array(Vd)[f2]; nn = np.cross(Pp[:, 1] - Pp[:, 0], Pp[:, 2] - Pp[:, 0])[:, :2] @ facing
        if (nn < 0).any(): f2 = f2[:, ::-1]
        Fd.extend([tuple(t) for t in f2])
    hw = DOOR_W / 2
    # a timber frame round the opening, outside and in (jambs and lintel 0.3 wide, 0.15 proud)
    for side in (1, -1):
        off = out * 0.15 * side
        for u0, u1, z0_, z1_ in ((-hw - 0.3, -hw, STORE_FLOOR, STORE_FLOOR + DOOR_H + 0.3),
                                 (hw, hw + 0.3, STORE_FLOOR, STORE_FLOOR + DOOR_H + 0.3),
                                 (-hw - 0.3, hw + 0.3, STORE_FLOOR + DOOR_H, STORE_FLOOR + DOOR_H + 0.3)):
            panel(mid + e * u0 + off, mid + e * u1 + off, z0_, z1_, out * side)
    # the plank door, standing open: hinged at one jamb, swung in against nothing (90 degrees), both faces
    hinge = mid - e * hw
    leaf_end = hinge - out * (DOOR_W - 0.1)
    panel(hinge - out * 0.05, leaf_end, STORE_FLOOR + 0.05, STORE_FLOOR + DOOR_H - 0.1, e)
    panel(hinge - out * 0.05, leaf_end, STORE_FLOOR + 0.05, STORE_FLOOR + DOOR_H - 0.1, -e)
    g2.add(np.array(Vd), np.array(Fd), GHA_TIMBER, UV=np.array(UVd))
    return len(edges_out), top, float(sum(q.area for q in parts)), (mid, e, out), parts

def trim_passage_ends(g, CL, frames):
    """the passages ran ~7 yd on into the house and the wing past their doors: those walls and roofs stood inside the rooms
    (the jagged beams over the doors inside) -> gone; the floor pieces stay (they lie under the rooms' own floors)"""
    P, M = g.faces(); Q = P.reshape(-1, 3); fr = {f['name']: f for f in frames}; n = 0
    for gi, name in ((1, 'Main House Door'), (2, "Neli's Wing Door")):
        da = project(CL[gi], fr[name]['c'][None])[0][0]; arc, dist = project(CL[gi], Q[:, :2])
        beyond = ((dist < 8) & (arc > da + 0.5)).reshape(-1, 3).all(1)       # wholly past the door (the roof over it stays)
        m = beyond & np.isin(M, (70, 71, 68, 80)); g.remove(m); n += int(m.sum())
    return n

def clear_tower(g3):
    """the tower's front (its outer window frames and a floor piece) reached 3 yd into the end of its passage"""
    P, M = g3.faces()
    inside = (np.abs(P[:, :, 0]) < 4.9) & (P[:, :, 1] > 29.4) & (P[:, :, 1] < 44.7) & (P[:, :, 2] > 70.15) & (P[:, :, 2] < 79.0)
    m = inside.any(1); g3.remove(m); return int(m.sum())

def clear_passage(g, gi, S, dz):
    """after the lift: a building's faces that now stand inside its passage (between the gallery's floor and roof, short of
    the doorway) go - the old cellar/base walls the passage used to pass over"""
    P, M = g.faces(); Q = P.reshape(-1, 3); arc, dist = project(S.CL[gi], Q[:, :2]); a0, a1 = S.ramp[gi]
    floor = Z0 + dz * S.ramp_s(gi, arc)
    ins = (dist < 4.85) & (arc > a0 - 1.0) & (arc < S.door_arc[gi] - 0.4) & (Q[:, 2] > floor + 0.1) & (Q[:, 2] < floor + 9.6)
    m = ins.reshape(-1, 3).any(1)
    # and just inside the building's door: the jagged remains of what the passage was cut through (roof and trim pieces
    # at door height) - a doorway-sized space 8 yd deep, floors kept
    da = S.door_arc[gi]; pl = S.CL[gi]
    t_end = pl[-1] - pl[-2]; t_end /= np.linalg.norm(t_end)
    k = np.searchsorted(np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))], da) - 1; k = int(np.clip(k, 0, len(pl) - 2))
    t = pl[k + 1] - pl[k]; t /= np.linalg.norm(t); nrm = np.array([-t[1], t[0]])
    dpos = pl[k] + t * (da - np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))][k])
    rel = Q[:, :2] - dpos; along = rel @ t; lat = rel @ nrm; fl = Z0 + dz
    n_ = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nz = n_[:, 2] / (np.linalg.norm(n_, axis=1) + 1e-9)
    box = ((along > 0.7) & (along < 8.0) & (np.abs(lat) < 4.6) & (Q[:, 2] > fl + 0.6) & (Q[:, 2] < fl + 9.0)).reshape(-1, 3)
    frag = box.all(1) & ~(nz > 0.85) & np.isin(M, (2, 3, 4, 5, 15, 18, 19, 255))
    m |= frag
    g.remove(m); return int(m.sum())

# ------------------------------------------------------------------ main
def main(IN, OUT):
    if os.path.exists(OUT): shutil.rmtree(OUT)
    shutil.copytree(IN, OUT)
    W = lambda d, gi: os.path.join(d, DIRW, 'ValemontManor_%03d.wmo' % gi)
    g0 = G.Group(W(IN, 0)); g1 = G.Group(W(IN, 1)); g2 = G.Group(W(IN, 2))
    print('group 0: %d passage floor pieces turned face-up' % flip_floors(g0))
    print('group 0: %d folded faces removed at the tower end' % unfold_tower(g0))
    frames = door_frames()
    print('group 0: %d faces of the posts standing in the hall doorways removed' % remove_posts(g0, frames))
    mv, ad = fit_doorways(g0, frames); print('group 0: %d jamb vertices moved out, %d wall faces added round the doors' % (mv, ad))
    CL = centerlines(g0)
    print('group 0: %d passage wall/roof faces removed inside the house and the wing' % trim_passage_ends(g0, CL, frames))
    g3 = G.Group(W(IN, 3)); print('group 3: %d tower faces cleared out of its passage' % clear_tower(g3))
    S = Shapes2(os.path.join(IN, DIRW), CL, frames); EL.stair_blocks(IN)
    # lift group 0 (rigid along the passages), groups 1 and 2 whole
    V0 = g0.movt.copy(); dz0 = S.lift(V0[:, 0], V0[:, 1], V0[:, 2], facade=True)
    # the old paving squares over the stairwells (elevation.py)
    P, M = g0.faces(); A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; cz = P[:, :, 2].mean(1); c = P.mean(1)
    inb = np.zeros(len(P), bool)
    for gi in (1, 2): inb |= S.hull[gi].contains_points(c[:, :2], radius=-2) | S.hull[gi].contains_points(c[:, :2], radius=2)
    patch = (M == 78) & (A < 0.2) & (cz > 69.8) & (cz < 70.1) & inb & (np.ptp(P[:, :, 2], axis=1) < 0.01); g0.remove(patch)
    g0.movt[:, 2] += dz0
    n_ft = footings(g0, V0, dz0, STONE)
    print('group 0: %d vertices lifted, %d paving squares removed, %d footing faces' % (int((dz0 > 0.01).sum()), int(patch.sum()), n_ft))
    boxes = {}
    for gi, g, dz in ((1, g1, EL.GHB_DZ), (2, g2, EL.GHA_DZ)):
        V0g = g.movt.copy(); g.movt[:, 2] += dz
        # footings under the building's own outer walls that now stand clear of the ground (outside walls only: faces
        # whose outward side looks away from the building's centre)
        cen = V0g[:, :2].mean(0); P0 = V0g[g.movi]; nn = np.cross(P0[:, 1] - P0[:, 0], P0[:, 2] - P0[:, 0])
        outward = ((P0.mean(1)[:, :2] - cen) * nn[:, :2]).sum(1) > 0
        lowz = P0[:, :, 2].min(1) + dz
        nf = footings(g, V0g, np.full(len(V0g), dz), GHA_STONE if gi == 2 else 8, foot=70.3 - dz + 0.6, min_lift=0.0,
                      region=outward & (lowz > 69.75) & (lowz < 71.2) & (project(S.CL[gi], P0.mean(1)[:, :2])[1] > 7.0))
        nc = clear_passage(g, gi, S, dz)
        print('group %d: +%.2f, %d footing faces, %d faces cleared out of its passage' % (gi, dz, nf, nc))
    sr = storage_room(g2, EL.GHA_DZ)
    print('group 2: storage room, %d wall sides, top %.2f, floor area %.0f yd2, doorway at %s' % (sr[0], sr[1], sr[2], None if sr[3] is None else (sr[3][0] + (CX, CY)).round(1)))
    if sr[3] is not None:
        mid, e, out = sr[3]
        json.dump(dict(door=list(mid), along=list(e), out=list(out), floor=STORE_FLOOR,
                       parts=[list(map(list, np.array(q.exterior.coords))) for q in sr[4]]),
                  open(os.path.join(OUT, 'storage_room.json'), 'w'))
    for gi, g in ((0, g0), (1, g1), (2, g2), (3, g3)): boxes[gi] = g.save(W(OUT, gi))
    lo, hi = G.update_root(os.path.join(IN, DIRW, 'ValemontManor.wmo'), os.path.join(OUT, DIRW, 'ValemontManor.wmo'), boxes)
    EL.edit_adts(IN, OUT, S, (lo, hi)); EL.edit_maps(IN, OUT, S)
    # Neli, her bed; the doors: every passage door centred in its (refitted) doorway, at its floor's new height
    C = json.load(open(COORDS_IN)); D = json.load(open(DOORS_IN))
    for k in ('neli', 'bed', 'bedside'):
        p = C[k]; p[2] += float(S.lift([p[0] - CX], [p[1] - CY])[0])
    fr = {f['name']: f for f in frames}
    for d in D:
        if d['name'] in fr:
            f = fr[d['name']]; d['x'], d['y'] = float(f['c'][0] + CX), float(f['c'][1] + CY)
            d['z'] = Z0 + float(S.lift([f['c'][0]], [f['c'][1]], [Z0 + 0.05], facade=True)[0])
    json.dump(C, open(os.path.join(OUT, 'coords.json'), 'w')); json.dump(D, open(os.path.join(OUT, 'doors.json'), 'w'), indent=1)
    print('Neli z %.2f, bed z %.2f; doors: %s' % (C['neli'][2], C['bed'][2], ', '.join('%s %.2f' % (d['name'], d['z']) for d in D)))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
