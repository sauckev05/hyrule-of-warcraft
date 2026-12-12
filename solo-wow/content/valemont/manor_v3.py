"""Valemont Manor round 3 (2026-12-11): the Castlevania-style two-floor rebuild, first part.
  - the hall (group 0) becomes two floors: a grand foyer open through both floors with twin stairs up to a gallery,
    four rooms on each floor round it (ground: cloakroom / guard room, dining room, servants' hall, kitchen;
    upper: sitting room, study, two guest bedrooms); the old hall floor (checker + runner) is kept;
  - the main house's north block (group 1) becomes the indoor garden: open through both floors, a raised garden bed
    with a fountain, twin stairs along the north wall up to galleries on both sides, railings, a plank ceiling;
  - furniture for every new room, and for the stable, greenhouse and crypt (chapel); the old furniture standing in
    the rebuilt spaces comes out (recorded in removed/).
Neli's wing and the tower already have two furnished floors and stay as they are; the passages and their doors too.
python3 manor_v3.py <in: installed manor dir (manor_v2 + manor_extras)> <out dir>"""
import sys, os, json, math, shutil, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wmo_geom as G, elevation as EL, entrance as E
import manor_extras as MX
from shapely.geometry import box, Polygon, Point, LineString
from shapely.ops import unary_union
import shapely
CX, CY = E.CX, E.CY
DIRW = EL.DIRW
UID0 = 0x56A21000                              # (0x56A20001 is the bridge's MODF id: doodad and WMO ids share one set in the client)

# ------------------------------------------------------------------ geometry builder
class B:
    """collects triangles per (material, flags) and adds them to a group as batches; uv scaled from world coords"""
    def __init__(self): self.tris = {}
    def _t(self, mat, fl, pts, uv):
        self.tris.setdefault((mat, fl), []).append((np.array(pts, float), np.array(uv, float)))
    def quad(self, p0, p1, p2, p3, mat, fl=0x20, s=0.15, two=False):
        """p0..p3 counter-clockwise seen from the front"""
        P = np.array([p0, p1, p2, p3], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= max(np.linalg.norm(n), 1e-9)
        if abs(n[2]) > 0.7: uv = P[:, :2] * s
        else:
            d = P[1, :2] - P[0, :2]; L = np.linalg.norm(d); d = d / L if L > 1e-6 else np.array([1.0, 0.0])
            uv = np.c_[(P[:, :2] @ d) * s, -P[:, 2] * s]
        self._t(mat, fl, P[[0, 1, 2]], uv[[0, 1, 2]]); self._t(mat, fl, P[[0, 2, 3]], uv[[0, 2, 3]])
        if two: self.quad(p3, p2, p1, p0, mat, fl, s)
    def tri_up(self, pts, z, mat, fl=0x20, s=0.125, down=False):
        P = [(x, y, z) for x, y in pts]
        P = P[::-1] if down else P
        uv = [(x * s, y * s) for x, y, _ in P]; self._t(mat, fl, P, uv)
    def obox(self, a, b, t, z0, z1, mat, fl=0x20, s=0.15, top=None, bottom=False, za=None):
        """an oriented box along a->b (2-D), thickness t, z0..z1 (za: (z0b, z1b) at b for a sloped box)"""
        a = np.array(a, float); b = np.array(b, float); d = b - a; L = np.linalg.norm(d)
        if L < 1e-4: return
        d /= L; n = np.array([-d[1], d[0]]) * t / 2
        z0b, z1b = (z0, z1) if za is None else za
        A0, A1, B1, B0 = a - n, a + n, b + n, b - n            # ccw from above
        lo = [(A0, z0), (B0, z0b), (B1, z0b), (A1, z0)]; hi = [(A0, z1), (B0, z1b), (B1, z1b), (A1, z1)]
        L3 = lambda p, z: (p[0], p[1], z)
        c = [L3(*q) for q in lo]; h = [L3(*q) for q in hi]
        for i in range(4):
            j = (i + 1) % 4
            self.quad(c[i], c[j], h[j], h[i], mat, fl, s)
        self.quad(h[0], h[1], h[2], h[3], top if top is not None else mat, fl, s)
        if bottom: self.quad(c[3], c[2], c[1], c[0], mat, fl, s)
    def wall(self, a, b, z0, z1, mat, doors=(), t=0.5, fl=0x20, trim=None):
        """a straight wall with door openings: doors = [(centre distance from a, width, height)]"""
        a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L
        cuts = sorted(doors); s0 = 0.0
        for (c, w, h) in cuts:
            l, r = c - w / 2, c + w / 2
            if l > s0 + 0.01: self.obox(a + d * s0, a + d * l, t, z0, z1, mat, fl)
            self.obox(a + d * l, a + d * r, t, z0 + h, z1, mat, fl, bottom=True)          # over the door
            if trim is not None:                                                          # a timber frame round it
                for side in (-1, 1):
                    q = a + d * (c + side * (w / 2 + 0.12))
                    self.obox(q - d * 0.13, q + d * 0.13, t + 0.12, z0, z0 + h + 0.25, trim, fl, s=0.33)
                self.obox(a + d * (l - 0.25), a + d * (r + 0.25), t + 0.12, z0 + h, z0 + h + 0.25, trim, fl, s=0.33, bottom=True)
            s0 = r
        if L > s0 + 0.01: self.obox(a + d * s0, b, t, z0, z1, mat, fl)
    def slab(self, poly, z, thick, mat_top, mat_bot, fl=0x20, edge=None, s=0.125):
        """a floor slab over a polygon (holes allowed): top at z, underside at z - thick, edges round every ring"""
        polys = getattr(poly, 'geoms', [poly])
        for p in polys:
            if p.area < 0.05: continue
            for t in shapely.constrained_delaunay_triangles(p).geoms:
                c = np.array(t.exterior.coords)[:3]; d1, d2 = c[1] - c[0], c[2] - c[0]
                if d1[0] * d2[1] - d1[1] * d2[0] < 0: c = c[::-1]
                self.tri_up(c, z, mat_top, fl, s)
                self.tri_up(c, z - thick, mat_bot, 0x24 if fl == 0x20 else fl, s, down=True)
            for ring in [p.exterior] + list(p.interiors):
                q = np.array(ring.coords)
                if ring.is_ccw == (ring is p.exterior): pass
                ccw = ring.is_ccw
                for i in range(len(q) - 1):
                    a, b = q[i], q[i + 1]
                    # outward from the slab: exterior ccw -> right-hand side is outside
                    if (ring is p.exterior) == ccw: p0, p1 = (b, a)
                    else: p0, p1 = (a, b)
                    self.quad((p1[0], p1[1], z - thick), (p0[0], p0[1], z - thick), (p0[0], p0[1], z), (p1[0], p1[1], z),
                              edge if edge is not None else mat_bot, 0x24, 0.33, two=True)
    def stairs(self, x0, x1, y0, y1, z0, z1, n, axis, sign, mat_tread, mat_side, fl=0x20):
        """n steps from z0 to z1 rising along axis (0: x, 1: y) in direction sign over the rectangle"""
        lo, hi = ((x0, x1) if axis == 0 else (y0, y1)); run = (hi - lo) / n; rise = (z1 - z0) / n
        for k in range(n):
            s0 = lo + k * run if sign > 0 else hi - (k + 1) * run
            s1 = s0 + run
            zt = z0 + (k + 1) * rise
            if axis == 0: a, b, t = ((s0, (y0 + y1) / 2), (s1, (y0 + y1) / 2), y1 - y0)
            else: a, b, t = (((x0 + x1) / 2, s0), ((x0 + x1) / 2, s1), x1 - x0)
            self.obox(a, b, t, z0 - 0.3 if k else z0 - 0.05, zt, mat_side, fl, s=0.15, top=mat_tread)
    def rail(self, a, b, za, zb, mat, h=1.1, fl=0x20, step=1.0):
        """a railing along a->b from floor height za to zb: top rail, bottom rail and balusters"""
        a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a)
        self.obox(a, b, 0.16, za + h - 0.14, za + h, mat, fl, s=0.33, bottom=True, za=(zb + h - 0.14, zb + h))
        self.obox(a, b, 0.12, za + 0.10, za + 0.22, mat, fl, s=0.33, bottom=True, za=(zb + 0.10, zb + 0.22))
        k = max(1, int(L // step))
        for i in range(k + 1):
            f = i / k; p = a + (b - a) * f; z = za + (zb - za) * f; d = (b - a) / L * 0.06
            self.obox(p - d, p + d, 0.12, z, z + h - 0.1, mat, fl, s=0.33)
    def add_to(self, g):
        n = 0
        for (mat, fl), L in self.tris.items():
            V = np.vstack([p for p, _ in L]); UV = np.vstack([u for _, u in L]); F = np.arange(len(V)).reshape(-1, 3)
            g.add(V, F, mat, UV=UV, flags=fl); n += len(F)
        return n

# ------------------------------------------------------------------ the hall
HALL_IN = (-27.4, 26.9, -27.4, 26.9)          # inside faces of the hall's outer walls (x0, x1, y0, y1)
HG, HU, HCEIL = 70.30, 78.50, 85.25            # floor, upper floor, the hall's own ceiling
HV = (-14.0, 14.0, -7.0, 7.0)                  # the foyer's opening through both floors
HS_X = (-14.0, 5.0); HS_Y = (7.4, 10.4)        # the twin stairs: x from (ground) .. to (upper), |y| band
HWALL, HTIMB, HCHECK, HCEILM, HSTONE, HRUNNER = 71, 80, 14, 19, 83, 72

def hall_rooms():
    x0, x1, y0, y1 = HALL_IN
    R = lambda a, b, c, d: box(min(a, b), min(c, d), max(a, b), max(c, d))
    ground = {'Cloakroom / guard room': R(x0, -4, 13, y1), 'Dining room': R(4, x1, 13, y1),
              "Servants' hall": R(x0, -4, -13, y0), 'Kitchen': R(4, x1, -13, y0)}
    upper = {'Sitting room': R(x0, 0, 13, y1), 'Study': R(0, x1, 13, y1),
             'Guest bedroom (south)': R(x0, 0, -13, y0), 'Guest bedroom (north)': R(0, x1, -13, y0)}
    return ground, upper

def build_hall(g):
    x0, x1, y0, y1 = HALL_IN
    # gut: everything inside the walls below the ceiling, except the old floor (checker, street, runner at 70.3-70.45)
    P, M = g.faces(); live = np.array([len(set(f)) == 3 for f in g.movi]); c = P.mean(1)
    inside = (c[:, 0] > x0 + 0.25) & (c[:, 0] < x1 - 0.25) & (c[:, 1] > y0 + 0.25) & (c[:, 1] < y1 - 0.25)
    old_floor = (P[:, :, 2].max(1) < 70.6)
    gut = live & inside & (P[:, :, 2].max(1) < HCEIL - 0.3) & ~old_floor
    g.remove(gut)
    b = B()
    # upper floor: the whole hall minus the opening and the two stairwells
    hole = unary_union([box(HV[0], HV[2], HV[1], HV[3]),
                        box(HS_X[0], HS_Y[0] - 0.4, HS_X[1], HS_Y[1] + 0.2), box(HS_X[0], -HS_Y[1] - 0.2, HS_X[1], -HS_Y[0] + 0.4)])
    upper = box(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3).difference(hole)
    b.slab(upper, HU, 0.35, HCHECK, HCEILM, edge=HTIMB)
    # partition walls: ground (to the underside of the upper floor) and upper (to the ceiling)
    D = lambda: (2.6, 4.2)
    for sy in (1, -1):
        Y = 13.0 * sy
        for xa, xb, dc in ((x0, -4.0, None), (4.0, x1, None)):
            L = xb - xa; door = (L / 2, 2.8, 4.2)
            b.wall((xa, Y), (xb, Y), HG, HU - 0.35, HWALL, doors=[door], trim=HTIMB)
        b.wall((-4.0, Y), (-4.0, Y + 14.4 * sy), HG, HU - 0.35, HWALL)            # the corridor's sides
        b.wall((4.0, Y), (4.0, Y + 14.4 * sy), HG, HU - 0.35, HWALL)
        # upper floor: rooms x0..0 and 0..x1, doors off the gallery clear of the stairwells
        b.wall((x0, Y), (0.0, Y), HU, HCEIL, HWALL, doors=[(6.4, 2.6, 4.0)], trim=HTIMB)
        b.wall((0.0, Y), (x1, Y), HU, HCEIL, HWALL, doors=[(16.0, 2.6, 4.0)], trim=HTIMB)
        b.wall((0.0, Y), (0.0, Y + 14.4 * sy), HU, HCEIL, HWALL, doors=[(7.0, 2.4, 4.0)], trim=HTIMB)
    # twin stairs up the sides of the opening, rising north (+x)
    for sy in (1, -1):
        ya, yb = sorted((HS_Y[0] * sy, HS_Y[1] * sy))
        b.stairs(HS_X[0], HS_X[1], ya, yb, HG, HU, 20, 0, 1, HCHECK, HSTONE)
        # rails: the inner side along the stair (over the opening) and the outer side along the gallery's edge
        yi = (HS_Y[0] - 0.1) * sy
        b.rail((HS_X[0], yi), (HS_X[1], yi), HG + 0.4, HU, HTIMB)
        yo = (HS_Y[1] + 0.25) * sy
        b.rail((HS_X[0], yo), (HS_X[1], yo), HU, HU, HTIMB)
        b.rail((HS_X[0], HS_Y[0] * sy - 0.4 * sy), (HS_X[0], yo), HU, HU, HTIMB)          # the stairwell's south end
        # the opening's long sides past the stair tops
        b.rail((HS_X[1], HV[3] * sy), (HV[1], HV[3] * sy), HU, HU, HTIMB)
    b.rail((HV[1], -HV[3]), (HV[1], HV[3]), HU, HU, HTIMB)                               # north end
    b.rail((HV[0], -HS_Y[0] + 0.4), (HV[0], HS_Y[0] - 0.4), HU, HU, HTIMB)                # south end
    # timber columns at the opening's corners, floor to ceiling
    for (px, py) in ((HV[0], HV[2]), (HV[0], HV[3]), (HV[1], HV[2]), (HV[1], HV[3])):
        b.obox((px - 0.35, py), (px + 0.35, py), 0.7, HG, HCEIL, HTIMB, s=0.33)
    n = b.add_to(g)
    return int(gut.sum()), n

# ------------------------------------------------------------------ the main house's indoor garden
MB_IN = (84.9, 99.7, -18.3, 19.2)
MG, MU, MCEIL = 71.66, 78.92, 85.6
MV = (86.5, 97.0, -11.0, 11.0)                  # the garden's opening through both floors (a landing strip south of it)
MS_X = (97.2, 99.7)                             # twin stairs along the north wall, rising outward from the middle
MS_Y = (1.2, 17.2)
MWALL, MTIMB, MCHECK, MCEILM, MSTONE, MVINES = 20, 3, 14, 19, 83, 53

def build_garden(g):
    x0, x1, y0, y1 = MB_IN
    P, M = g.faces(); live = np.array([len(set(f)) == 3 for f in g.movi]); c = P.mean(1)
    inside = (c[:, 0] > x0 + 0.2) & (c[:, 0] < x1 - 0.2) & (c[:, 1] > y0 + 0.2) & (c[:, 1] < y1 - 0.2)
    gut = live & inside & (P[:, :, 2].max(1) < MCEIL - 0.2) & (P[:, :, 2].min(1) > MG - 3.0)
    g.remove(gut)
    b = B()
    blk = box(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3)
    b.slab(blk, MG, 0.3, MCHECK, MCHECK)                                       # the garden floor
    hole = unary_union([box(MV[0], MV[2], MV[1], MV[3]),
                        box(MS_X[0] - 0.2, -MS_Y[1], MS_X[1] + 0.3, MS_Y[1])])
    b.slab(blk.difference(hole), MU, 0.35, MCHECK, MCEILM, edge=MTIMB)         # the galleries
    ceil = box(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3)
    for t in shapely.constrained_delaunay_triangles(ceil).geoms:                  # a plank ceiling over it all
        cc = np.array(t.exterior.coords)[:3]; d1, d2 = cc[1] - cc[0], cc[2] - cc[0]
        if d1[0] * d2[1] - d1[1] * d2[0] < 0: cc = cc[::-1]
        b.tri_up(cc, MCEIL, 28, 0x24, 0.2, down=True)
    for yy in np.arange(y0 + 2.0, y1, 4.0): b.obox((x0, yy), (x1, yy), 0.5, MCEIL - 0.6, MCEIL, MTIMB, s=0.33, bottom=True)
    # twin stairs: from the middle of the north wall (ground) outward to each side gallery (upper)
    for sy in (1, -1):
        ya, yb = sorted((MS_Y[0] * sy, MS_Y[1] * sy))
        b.stairs(MS_X[0], MS_X[1], ya, yb, MG, MU, 18, 1, sy, MCHECK, MSTONE)
        b.rail((MS_X[0] - 0.1, MS_Y[0] * sy), (MS_X[0] - 0.1, MS_Y[1] * sy), MG + 0.4, MU, MTIMB)
        # the galleries' edges over the garden
        b.rail((MV[0], MV[3] * sy), (MV[1] + 0.2, MV[3] * sy), MU, MU, MTIMB)
        b.rail((MV[0], 0.0), (MV[0], MV[3] * sy), MU, MU, MTIMB)                    # the landing's edge
        b.rail((MV[1] + 0.2, MV[3] * sy), (MV[1] + 0.2, MS_Y[1] * sy), MU, MU, MTIMB)
    # the raised garden bed: stone kerb 0.6 high, vines on top
    gx0, gx1, gy0, gy1 = 88.3, 95.3, -7.0, 7.0
    for (a, bb) in (((gx0, gy0), (gx1, gy0)), ((gx1, gy0), (gx1, gy1)), ((gx1, gy1), (gx0, gy1)), ((gx0, gy1), (gx0, gy0))):
        b.obox(a, bb, 0.6, MG, MG + 0.6, MSTONE)
    b.slab(box(gx0 + 0.3, gy0 + 0.3, gx1 - 0.3, gy1 - 0.3), MG + 0.5, 0.1, MVINES, MVINES, fl=0x24, s=0.25)
    # timber columns at the opening's corners
    for (px, py) in ((MV[0], MV[2]), (MV[0], MV[3]), (MV[1], MV[2]), (MV[1], MV[3])):
        b.obox((px - 0.35, py), (px + 0.35, py), 0.7, MG, MCEIL, MTIMB, s=0.33)
    n = b.add_to(g)
    return int(gut.sum()), n

# ------------------------------------------------------------------ furniture
def F(model, x, y, z, yaw_deg, s=1.0):
    """local manor coords; yaw: where the model's +x (its front) points, degrees from +x (north) toward +y (west)"""
    return (model, x + CX, y + CY, z, math.radians(yaw_deg), s)

def chandelier(x, y, ceil, s=0.42):
    return F('World\\Azeroth\\Karazahn\\PassiveDoodads\\Chandeliers\\KarazanChandelier_01.mdx', x, y, ceil - 13.14 * s - 0.1, 0, s)

P_ = {
    'cand': 'World\\Generic\\Human\\Passive Doodads\\Candelabras\\CandelabraTall01.mdx',
    'armor': 'World\\Generic\\Human\\Passive Doodads\\Armor\\ArmorStand.mdx',
    'rug': 'World\\Generic\\Human\\Passive Doodads\\Rugs\\KarazahnRugPurple.mdx',
    'bear': 'World\\Generic\\Human\\Passive Doodads\\Rugs\\GeneralBearskinRug01.mdx',
    'srug': 'World\\Lordaeron\\Scholomance\\PassiveDoodads\\Candles\\Scholme_PurpleRug.mdx',
    'tbig': 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Tables\\KarazahnTableBig.mdx',
    'tsmall': 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Tables\\KarazahnTableSmall.mdx',
    'chair': 'World\\Generic\\Human\\Passive Doodads\\Chairs\\GeneralChairHighEnd01.mdx',
    'schair': 'World\\Generic\\Human\\Passive Doodads\\Chairs\\ShadowfangChair01.mdx',
    'ochair': 'World\\Generic\\Dwarf\\Passive Doodads\\Chairs\\IronforgeChair_Ornate01.mdx',
    'otable': 'World\\Generic\\Dwarf\\Passive Doodads\\Tables\\DwarvenTableOrnate01.mdx',
    'cauldron': 'World\\Generic\\Human\\Passive Doodads\\Cauldrons\\Cauldron.mdx',
    'stove': 'World\\Generic\\Human\\Passive Doodads\\Stoves\\potbellystove.mdx',
    'counter': 'World\\Generic\\Human\\Passive Doodads\\Counters\\DuskwoodShopCounter.mdx',
    'barrel': 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Barrel\\KarazahnBarrel02.mdx',
    'keg': 'World\\Generic\\Human\\Passive Doodads\\BeerKegs\\BeerKeg02.mdx',
    'crate': 'World\\Generic\\Human\\Passive Doodads\\Crates\\StormwindCrate01.mdx',
    'dummy': 'World\\Generic\\Human\\Passive Doodads\\TrainingDummies\\WoodenDummy.mdx',
    'rack': 'World\\Generic\\Human\\Passive Doodads\\WeaponRacks\\GunRack01A.mdx',
    'wardrobe': 'World\\Generic\\Human\\Passive Doodads\\Wardrobe\\DuskwoodWardrobe01.mdx',
    'bed': 'World\\Generic\\Human\\Passive Doodads\\Beds\\DuskwoodBed.mdx',
    'canopy': 'World\\Dungeon\\GoldshireInn\\InnBedCanopy\\InnBedCanopy.mdx',
    'dresser': 'World\\Generic\\NightElf\\Passive Doodads\\Dressers\\NE_Dresser01.mdx',
    'screen': 'World\\Generic\\NightElf\\Passive Doodads\\Screens\\NE_Screen01.mdx',
    'desk': 'World\\Generic\\Human\\Passive Doodads\\Desks\\FancyDesk01.mdx',
    'shelf': 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Bookshelves\\KarazahnBookshelfLarge.mdx',
    'globe': 'World\\Generic\\Human\\Passive Doodads\\Globes\\Globe01.mdx',
    'paint6': 'World\\Generic\\Human\\Passive Doodads\\Artwork\\Painting06.mdx',
    'paint10': 'World\\Generic\\Human\\Passive Doodads\\Artwork\\Painting10.mdx',
    'paint14': 'World\\Generic\\Human\\Passive Doodads\\Artwork\\Painting14.mdx',
    'paint15': 'World\\Generic\\Human\\Passive Doodads\\Artwork\\Painting15.mdx',
    'tapestry': 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Tapestry\\KarazanTapestry01.mdx',
    'fountain': 'World\\Generic\\Human\\Passive Doodads\\Fountains\\StormwindFountain01.mdx',
    'bush': 'World\\Azeroth\\Duskwood\\PassiveDoodads\\Bushes\\DuskwoodBush03.mdx',
    'bush1': 'World\\Azeroth\\Duskwood\\PassiveDoodads\\Bushes\\DuskwoodBush01.mdx',
    'tree': 'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTree07.mdx',
    'flower': 'World\\Azeroth\\Elwynn\\PassiveDoodads\\Flowers\\ElwynnFlower01.mdx',
    'flower2': 'World\\Azeroth\\Elwynn\\PassiveDoodads\\Flowers\\ElwynnFlower02.mdx',
    'hay': 'World\\Generic\\Human\\Passive Doodads\\Haystacks\\haystack01.mdx',
    'trough': 'World\\Generic\\Human\\Passive Doodads\\Troughs\\WaterTroughSmall01.mdx',
    'feed': 'World\\Generic\\Human\\Passive Doodads\\Troughs\\FeedTroph01.mdx',
    'pew': 'World\\Generic\\Human\\Passive Doodads\\Pews\\GeneralChurchPew01.mdx',
    'altar': 'World\\Generic\\Human\\Passive Doodads\\Altars\\GeneralAltar01.mdx',
    'coffin': 'World\\Generic\\Human\\Passive Doodads\\Coffins\\Coffin.mdx',
    'sarc': 'World\\Generic\\Human\\Passive Doodads\\Sarcophagus\\Sarcophagus.mdx',
    'candle': 'World\\Generic\\Human\\Passive Doodads\\Candles\\Candle01.mdx',
    'skullc': 'World\\Generic\\Human\\Passive Doodads\\Candles\\SkullCandle01.mdx',
    'brazier': 'World\\Generic\\Orc\\Passive Doodads\\Braziers\\MediumBrazierPurple01.mdx',
    'lantern': 'World\\Generic\\Dwarf\\Passive Doodads\\Lanterns\\DwarvenHangingLanternMedium01.mdx',
    'bread': 'World\\Generic\\Human\\Passive Doodads\\Food\\BreadLoaf01.mdx',
    'mug': 'World\\Generic\\Human\\Passive Doodads\\Mugs\\Mug01.mdx',
    'doll': 'World\\Generic\\Human\\Passive Doodads\\Dolls\\RagDoll01.mdx',
    'swamp': 'World\\Generic\\Passive Doodads\\Plants\\SwampPlant03.mdx',
}

def resolve(path):
    """the model's real path in the client (folder names in P_ are guesses for the less common ones)"""
    import m2x
    stem = path.split('\\')[-1].rsplit('.', 1)[0]; real = m2x.find(stem)
    assert real, 'model not in the client: ' + stem
    return real.rsplit('.', 1)[0] + '.mdx'

def furniture():
    A = []
    x0, x1, y0, y1 = HALL_IN; g, u = HG, HU
    # --- the foyer: chandelier over the opening, rug under it, armour stands and candelabras along the walls
    A.append(chandelier(0.0, 0.0, HCEIL, 0.5))
    A.append(F(P_['rug'], 0.0, 0.0, g + 0.15, 0, 1.6))
    for xx in (-22.0, 20.0):
        for sy in (1, -1): A.append(F(P_['armor'], xx, 11.8 * sy, g, -90 * sy, 1.3))
    for sy in (1, -1):
        A.append(F(P_['cand'], -25.5, 4.5 * sy, g, 0, 1.3)); A.append(F(P_['cand'], 25.0, 4.5 * sy, g, 180, 1.3))
        A.append(F(P_['cand'], 22.0, 11.5 * sy, u, -90 * sy, 1.2)); A.append(F(P_['cand'], -24.0, 11.5 * sy, u, -90 * sy, 1.2))
    # --- dining room (ground, north-west): long table, eight chairs, chandelier, sideboard, paintings
    cx, cy = 15.5, 20.2
    A.append(F(P_['tbig'], cx - 2.3, cy, g, 0, 1.0)); A.append(F(P_['tbig'], cx + 2.3, cy, g, 0, 1.0))
    for k, xx in enumerate((cx - 3.5, cx - 1.2, cx + 1.2, cx + 3.5)):
        A.append(F(P_['chair'], xx, cy + 2.4, g, -90, 1.0)); A.append(F(P_['chair'], xx, cy - 2.4, g, 90, 1.0))
    A.append(F(P_['chair'], cx - 6.5, cy, g, 0, 1.0)); A.append(F(P_['chair'], cx + 6.5, cy, g, 180, 1.0))
    A.append(chandelier(cx, cy, HU - 0.35, 0.3))
    A.append(F(P_['dresser'], x1 - 0.7, cy, g, 180, 1.2))
    A.append(F(P_['paint6'], cx - 3.0, y1 - 0.15, g + 3.2, -90, 1.2)); A.append(F(P_['paint10'], cx + 3.0, y1 - 0.15, g + 3.2, -90, 1.2))
    A.append(F(P_['cand'], 5.0, 14.2, g, 0, 1.1)); A.append(F(P_['cand'], x1 - 1.0, 14.2, g, 180, 1.1))
    # --- kitchen (ground, north-east): stove, cauldron, counters with bread and mugs, barrels, kegs, crates
    A.append(F(P_['stove'], x1 - 1.2, -20.0, g, 180, 1.2)); A.append(F(P_['cauldron'], 20.0, -20.0, g, 0, 1.3))
    A.append(F(P_['counter'], 12.0, y0 + 1.0, g, 90, 1.2)); A.append(F(P_['counter'], 6.5, y0 + 1.0, g, 90, 1.2))
    A.append(F(P_['bread'], 12.0, y0 + 1.2, g + 1.6, 0, 3.0)); A.append(F(P_['mug'], 11.0, y0 + 1.1, g + 1.6, 0, 2.0))
    A.append(F(P_['mug'], 7.0, y0 + 1.1, g + 1.6, 40, 2.0))
    A.append(F(P_['tsmall'], 12.0, -18.5, g, 0, 1.0))
    for xx in (24.5, 22.8):
        A.append(F(P_['barrel'], xx, -14.2, g, 90, 1.0))
    A.append(F(P_['keg'], x1 - 1.0, -15.0, g, 0, 1.0)); A.append(F(P_['crate'], 5.2, -26.0, g, 10, 1.0)); A.append(F(P_['crate'], 5.2, -24.6, g, -8, 1.0))
    A.append(F(P_['lantern'], 15.0, -20.0, HU - 1.9, 0, 1.0))
    # --- cloakroom / guard room (ground, south-west): armour, weapon racks, training dummies, wardrobes
    for xx in (-24.0, -20.5, -17.0): A.append(F(P_['armor'], xx, y1 - 0.8, g, -90, 1.3))
    A.append(F(P_['rack'], -10.5, y1 - 0.4, g, -90, 1.4)); A.append(F(P_['rack'], -7.0, y1 - 0.4, g, -90, 1.4))
    A.append(F(P_['dummy'], -17.0, 19.5, g, 0, 1.2)); A.append(F(P_['dummy'], -11.0, 19.5, g, 0, 1.2))
    A.append(F(P_['wardrobe'], x0 + 0.5, 17.0, g, 0, 1.1)); A.append(F(P_['wardrobe'], x0 + 0.5, 22.0, g, 0, 1.1))
    A.append(F(P_['bear'], -14.0, 19.5, g + 0.02, 0, 1.0))
    A.append(F(P_['cand'], -5.0, 14.2, g, 180, 1.1))
    # --- servants' hall (ground, south-east): beds, a table and chairs, wardrobes
    for yy in (-16.5, -21.0): A.append(F(P_['bed'], x0 + 2.6, yy, g, 0, 1.0))
    A.append(F(P_['wardrobe'], x0 + 0.5, -25.6, g, 0, 1.0))
    A.append(F(P_['tsmall'], -14.0, -20.0, g, 0, 1.0))
    for (dx, dy, yw) in ((-2.6, 0, 0), (2.6, 0, 180), (0, 1.6, -90), (0, -1.6, 90)): A.append(F(P_['schair'], -14.0 + dx, -20.0 + dy, g, yw, 1.0))
    A.append(F(P_['dresser'], -8.0, y0 + 0.7, g, 90, 1.0)); A.append(F(P_['candle'], -14.0, -20.0, g + 1.36, 0, 1.5))
    A.append(F(P_['lantern'], -14.0, -20.0, HU - 1.9, 0, 1.0))
    # --- sitting room (upper, south-west): rug, armchairs round a small table, a screen, paintings, candles
    sx, sy_ = -14.0, 20.0
    A.append(F(P_['srug'], sx, sy_, u + 0.02, 0, 1.3)); A.append(F(P_['otable'], sx, sy_, u, 0, 0.8))
    for (dx, dy, yw) in ((-2.6, 0, 0), (2.6, 0, 180), (0, 2.6, -90), (0, -2.6, 90)): A.append(F(P_['ochair'], sx + dx, sy_ + dy, u, yw, 0.8))
    A.append(F(P_['screen'], x0 + 0.3, 21.0, u, 0, 1.1)); A.append(F(P_['paint14'], -20.0, y1 - 0.15, u + 3.0, -90, 1.2))
    A.append(F(P_['paint15'], -8.0, y1 - 0.15, u + 3.0, -90, 1.2)); A.append(F(P_['cand'], -3.5, 25.5, u, 180, 1.1))
    A.append(chandelier(sx, sy_, HCEIL, 0.25))
    # --- study (upper, north-west): desk and chair, bookshelves along the outer wall, globe
    A.append(F(P_['desk'], 14.0, 18.5, u, 180, 1.1)); A.append(F(P_['ochair'], 16.0, 18.5, u, 180, 0.8))
    for xx in (5.0, 9.5, 14.0, 18.5, 23.0): A.append(F(P_['shelf'], xx, y1 - 1.0, u, 0, 0.75))
    A.append(F(P_['globe'], 22.0, 16.0, u, 0, 1.2)); A.append(F(P_['bear'], 14.0, 21.0, u + 0.02, 90, 0.9))
    A.append(F(P_['cand'], 9.5, 14.2, u, 0, 1.1)); A.append(chandelier(14.0, 20.0, HCEIL, 0.25))
    # --- two guest bedrooms (upper, east side)
    for (bx0, bx1) in ((x0, 0.0), (0.0, x1)):
        mx = (bx0 + bx1) / 2
        A.append(F(P_['canopy'], mx, y0 + 3.4, u, 90, 0.85)); A.append(F(P_['rug'], mx, -19.5, u + 0.02, 0, 0.7))
        A.append(F(P_['wardrobe'], bx0 + (0.6 if bx0 < 0 else 0.6), -16.0, u, 0, 1.0))
        A.append(F(P_['dresser'], bx1 - 0.8, -22.0, u, 180, 1.0)); A.append(F(P_['candle'], bx1 - 0.8, -22.6, u + 2.1, 0, 1.4))
        A.append(F(P_['cand'], mx + 4.0, y0 + 0.9, u, 90, 1.0)); A.append(chandelier(mx, -20.0, HCEIL, 0.22))
    # --- the indoor garden (main house north block)
    gz = MG; uz = MU
    A.append(F(P_['fountain'], 91.8, 0.0, gz + 0.5, 0, 0.42))
    for (xx, yy) in ((89.4, -5.8), (89.4, 5.8), (94.2, -5.8), (94.2, 5.8)): A.append(F(P_['bush'], xx, yy, gz + 0.5, 45, 0.25))
    for yy in (-3.8, 3.8): A.append(F(P_['tree'], 94.6, yy, gz + 0.5, 30, 0.07))
    import random; rng = random.Random(7)
    for k in range(18):
        xx = rng.uniform(88.9, 94.7); yy = rng.uniform(-6.4, 6.4)
        if abs(xx - 91.8) < 2.8 and abs(yy) < 2.8: continue
        A.append(F(P_['flower' if k % 2 else 'flower2'], xx, yy, gz + 0.5, rng.uniform(0, 360), 1.3))
    for yy in (-16.5, 16.5): A.append(F(P_['swamp'], 86.3, yy, gz, 0, 1.0))
    for (xx, yy) in ((86.0, -12.0), (86.0, 12.0)): A.append(F(P_['cand'], xx, yy, gz, 0, 1.3))
    A.append(chandelier(91.8, 0.0, MCEIL - 0.6, 0.38))
    for yy in (-15.0, 15.0): A.append(F(P_['cand'], 85.6, yy, uz, 0, 1.1)); A.append(F(P_['paint10' if yy > 0 else 'paint6'], 92.0, 19.0 if yy > 0 else -18.1, uz + 3.0, -90 if yy > 0 else 90, 1.2))
    # --- stable: hay, troughs, barrels, a lantern
    for (xx, yy, yw) in ((-60.0, -21.0, 0), (-56.0, -21.2, 20), (-52.0, -21.0, -15)): A.append(F(P_['hay'], xx, yy, 69.96, yw, 2.0))
    A.append(F(P_['trough'], -58.0, -36.5, 69.96, 90, 1.2)); A.append(F(P_['feed'], -51.0, -36.8, 69.96, 90, 1.3))
    A.append(F(P_['barrel'], -49.0, -23.0, 69.96, 0, 1.0)); A.append(F(P_['crate'], -49.0, -36.0, 69.96, 0, 1.0))
    A.append(F(P_['lantern'], -56.0, -30.0, 75.0, 0, 0.9))
    # --- greenhouse: bushes, plants and flowers in rows, a small table
    for (xx, yy) in ((36.0, -94.0), (36.0, -106.0), (48.0, -94.0), (48.0, -106.0)): A.append(F(P_['bush1'], xx, yy, 69.96, 45, 0.25))
    for k in range(14):
        xx = 34.5 + (k % 7) * 2.2; yy = -97.5 if k < 7 else -102.5
        A.append(F(P_['flower' if k % 2 else 'flower2'], xx, yy, 69.96, k * 50, 1.6))
    A.append(F(P_['tsmall'], 42.0, -100.0, 69.96, 0, 0.8)); A.append(F(P_['swamp'], 32.5, -100.0, 69.96, 0, 1.2)); A.append(F(P_['swamp'], 51.5, -100.0, 69.96, 0, 1.2))
    # --- crypt chapel: pews facing the altar, coffins, candles
    for xx in (99.0, 102.0, 105.0):
        for yy in (57.5, 66.5): A.append(F(P_['pew'], xx, yy, 70.16, 0, 1.0))
    A.append(F(P_['altar'], 110.0, 62.0, 70.16, 180, 1.1))
    for yy in (59.5, 64.5): A.append(F(P_['cand'], 112.5, yy, 70.16, 180, 1.1))
    A.append(F(P_['sarc'], 114.0, 62.0, 70.16, 90, 1.2)); A.append(F(P_['skullc'], 110.5, 61.0, 70.16 + 1.31, 0, 1.5))
    return [(resolve(m), X, Y, Z, yw, s) for (m, X, Y, Z, yw, s) in A]

def gutted(X, Y, Z):
    x, y = X - CX, Y - CY
    hx0, hx1, hy0, hy1 = HALL_IN
    if hx0 < x < hx1 and hy0 < y < hy1 and 69.0 < Z < HCEIL + 0.5: return 'hall rebuilt on two floors (round 3, 2026-12-11)'
    mx0, mx1, my0, my1 = MB_IN
    if mx0 - 0.3 < x < mx1 + 0.3 and my0 - 0.3 < y < my1 + 0.3 and 70.0 < Z < MCEIL + 1.0: return "main house's north block rebuilt as the indoor garden (round 3, 2026-12-11)"
    return None

def main(IN, OUT):
    if os.path.exists(OUT): shutil.rmtree(OUT)
    shutil.copytree(IN, OUT)
    W = lambda d, gi: os.path.join(d, DIRW, 'ValemontManor_%03d.wmo' % gi)
    boxes = {}
    g0 = G.Group(W(IN, 0)); r0 = build_hall(g0); g0.save(W(OUT, 0)); boxes[0] = g0.bbox()
    g1 = G.Group(W(IN, 1)); r1 = build_garden(g1); g1.save(W(OUT, 1)); boxes[1] = g1.bbox()
    print('hall: %d old faces out, %d new; garden: %d out, %d new' % (r0[0], r0[1], r1[0], r1[1]))
    G.update_root(os.path.join(IN, DIRW, 'ValemontManor.wmo'), os.path.join(OUT, DIRW, 'ValemontManor.wmo'), boxes)
    # doodads: the old furniture in the rebuilt spaces out, the new in
    adds = furniture(); by_tile = {}
    for k, a in enumerate(adds): by_tile.setdefault(MX.tile_of(a[1], a[2]), []).append((UID0 + k, a))
    assert set(by_tile) <= set(EL.TILES), set(by_tile)
    remove = {}
    for tx, ty in EL.TILES:
        p = os.path.join(OUT, 'World', 'Maps', 'Azeroth', 'Azeroth_%d_%d.adt' % (tx, ty)); b = open(p, 'rb').read(); top = E.top_chunks(b)
        mddf = next(q for t, q in top if t == 'MDDF')
        for i in range(len(mddf) // 36):
            q = struct.unpack_from('<II3f3fHH', mddf, i * 36); X, Y, Z = E.C - q[4], E.C - q[2], q[3]
            why = gutted(X, Y, Z)
            if why and q[1] < UID0: remove[q[1]] = why
    records = []
    for tx, ty in EL.TILES:
        p = os.path.join(OUT, 'World', 'Maps', 'Azeroth', 'Azeroth_%d_%d.adt' % (tx, ty))
        r = MX.edit_tile(p, by_tile.get((tx, ty), []), remove, Polygon(), records)
        print('  Azeroth_%d_%d: %d removed, %d new' % (tx, ty, r[0], r[1]))
    json.dump(dict(added=[dict(uid=UID0 + k, model=a[0], X=a[1], Y=a[2], Z=a[3], yaw=a[4], scale=a[5]) for k, a in enumerate(adds)],
                   removed=records), open(os.path.join(OUT, 'round3.json'), 'w'), indent=1)
    print('furniture: %d placed, %d old pieces out' % (len(adds), len(records)))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
