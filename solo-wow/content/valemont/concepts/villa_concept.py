"""Concept only (NOT for the game): Castlevania-64-style villa touches for Valemont, built from WoW assets, for renders.
  - front courtyard: kept to the current front area (shore wall + buildings), closed on its two open sides by
    Duskwood iron fence, the Duskwood cemetery-gate arch where the drive meets the shore wall, low hedges along the
    drive, lion statues at the front steps (the two fountains and the lamps stay);
  - main house: a two-storey indoor garden (atrium) - the upper floor opened over the middle of the main block,
    a raised garden bed with a fountain, bushes and two small trees, twin stairs up the side walls to a gallery.
python3 villa_concept.py <manor dir (manor_v2+extras output)> <concept dir> <dd.json in> <dd.json out> <boxes.json>
The concept dir gets a copy of group 1 with the atrium opened; boxes.json lists the hedge/stair/gallery/rail boxes."""
import sys, os, json, math, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import entrance as E, elevation as EL, wmo_geom as G, m2x
CX, CY = E.CX, E.CY
SRC, DST, DDI, DDO, BOX = sys.argv[1:6]
F0, F1 = 71.8, 78.6                          # the main house's ground and upper floors
AT = (85.8, 101.2, -15.2, 15.2)              # the atrium box (local x0, x1, y0, y1)
CEIL = 86.3                                  # the atrium's ceiling (the upper floor's ceiling height)
GAL_X = 97.0                                 # the gallery: x >= GAL_X stays floored at F1

def npz(stem):
    path = m2x.find(stem); key = path.lower().replace('\\', '_').replace(' ', '_').rsplit('.', 1)[0]
    return '/tmp/v2/dd/%s.npz' % key, path

def place(stem, x, y, z, yaw_deg, s, local=True):
    f, path = npz(stem)
    if not os.path.exists(f):                # mesh it with the same cache code as dd_cache.py
        sys.argv_bak = sys.argv
        import importlib.util
        spec = importlib.util.spec_from_file_location('ddc', os.path.join(HERE, '..', 'render_extras', 'dd_cache.py'))
        src = open(spec.origin).read(); src = src[:src.index('inst = []')]
        g = {'__name__': 'ddc'}; exec(compile(src.replace("d, out = sys.argv[1], sys.argv[2]", "d = out = None"), 'ddc', 'exec'), g); g['load'](path)
    X, Y = (x + CX, y + CY) if local else (x, y)
    return dict(f=f, X=X, Y=Y, Z=z, rot=[0.0, (yaw_deg + 180.0) % 360.0, 0.0], s=s, uid=0)

def main():
    if os.path.exists(DST): shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    # ---- open the atrium in group 1
    p = os.path.join(DST, EL.DIRW, 'ValemontManor_001.wmo'); g = G.Group(p); P, M = g.faces()
    x0, x1, y0, y1 = AT
    inside = (P[:, :, 0].min(1) > x0) & (P[:, :, 0].max(1) < x1) & (P[:, :, 1].min(1) > y0) & (P[:, :, 1].max(1) < y1)
    zmin, zmax = P[:, :, 2].min(1), P[:, :, 2].max(1)
    walls_furniture = inside & (zmin > F0 + 0.4) & (zmax < CEIL) & ~((zmax < F1 + 0.6) & (zmin > F1 - 0.9) & (P[:, :, 0].min(1) >= GAL_X - 0.05))
    g.remove(walls_furniture); g.save(p)
    print('atrium: %d faces of group 1 opened' % walls_furniture.sum())
    # ---- boxes: (name, colour, x0, x1, y0, y1, z0, z1)  local coords
    B = []
    hedge = (0.16, 0.30, 0.12); stone = (0.42, 0.40, 0.38); wood = (0.33, 0.22, 0.14); grass = (0.20, 0.38, 0.14); iron = (0.08, 0.08, 0.09)
    # front: low hedges either side of the drive (gap at the fountains and lamps), 1.3 high, 1.2 thick
    for s in (1, -1):
        for a, b in ((-50, -78), (-88, -106), (-125, -133)):
            B.append(('hedge', hedge, b, a, s * 5.0 - 0.6, s * 5.0 + 0.6, 69.6, 71.1))
    # atrium garden bed: stone border 0.6 high, grass top
    gx0, gx1, gy0, gy1 = 88.0, 95.0, -8.0, 8.0
    B.append(('bed', stone, gx0, gx1, gy0, gy1, F0, F0 + 0.6))
    B.append(('grass', grass, gx0 + 0.4, gx1 - 0.4, gy0 + 0.4, gy1 - 0.4, F0 + 0.6, F0 + 0.62))
    # gallery slab edge + railing (the slab itself is the kept upper floor)
    B.append(('gallery_edge', wood, GAL_X - 0.25, GAL_X, y0 + 0.2, y1 - 0.2, F1 - 0.6, F1))
    B.append(('rail', wood, GAL_X - 0.2, GAL_X, -10.6, 10.6, F1 + 1.05, F1 + 1.25))
    for yy in np.arange(-10.5, 10.6, 1.5): B.append(('baluster', wood, GAL_X - 0.15, GAL_X - 0.05, yy - 0.06, yy + 0.06, F1, F1 + 1.05))
    # twin stairs up the side walls: 2.8 wide, from x 86.2 (ground) to GAL_X (upper floor), 20 steps
    n = 20; run = (GAL_X - 86.2) / n; rise = (F1 - F0) / n
    for s in (1, -1):
        ya, yb = sorted((s * 11.9, s * 14.7))
        for k in range(n):
            B.append(('step', stone, 86.2 + k * run, 86.2 + (k + 1) * run + 0.02, ya, yb, F0, F0 + (k + 1) * rise))
        yr = s * 11.75
        for k in range(0, n, 2):                                   # stair rail posts and the rail as short slanted boxes
            B.append(('post', wood, 86.2 + k * run, 86.2 + k * run + 0.12, yr - 0.06, yr + 0.06, F0 + k * rise, F0 + k * rise + 1.2))
            B.append(('srail', wood, 86.2 + k * run, 86.2 + (k + 2) * run, yr - 0.08, yr + 0.08, F0 + k * rise + 1.1, F0 + (k + 2) * rise + 1.25))
    # a dark timber ceiling with beams over the atrium, a glazed lantern skylight over the garden bed
    dark = (0.18, 0.12, 0.08); glass = (0.70, 0.85, 0.95)
    for (a0, a1, b0, b1) in ((x0, gx0, y0, y1), (gx1, x1, y0, y1), (gx0, gx1, y0, gy0), (gx0, gx1, gy1, y1)):
        B.append(('ceiling', dark, a0, a1, b0, b1, CEIL, CEIL + 0.2))
    for yy in np.arange(-13.5, 14, 4.5): B.append(('beam', wood, x0, x1, yy - 0.3, yy + 0.3, CEIL - 0.6, CEIL))
    B.append(('skylight', glass, gx0, gx1, gy0, gy1, CEIL + 3.0, CEIL + 3.1))
    for (a0, a1, b0, b1) in ((gx0, gx1, gy0, gy0 + 0.1), (gx0, gx1, gy1 - 0.1, gy1), (gx0, gx0 + 0.1, gy0, gy1), (gx1 - 0.1, gx1, gy0, gy1)):
        B.append(('lantern', glass, a0, a1, b0, b1, CEIL, CEIL + 3.0))
    # front gate: two stone pillars with caps where the drive meets the shore wall (the iron leaves stand open)
    for sy in (1, -1):
        B.append(('pillar', stone, -134.0, -132.4, sy * 6.0 - 0.8, sy * 6.0 + 0.8, 69.4, 75.4))
        B.append(('cap', stone, -134.3, -132.1, sy * 6.0 - 1.1, sy * 6.0 + 1.1, 75.4, 75.9))
    json.dump(dict(local=True, CX=CX, CY=CY, boxes=B), open(BOX, 'w'))
    # ---- doodads
    dd = json.load(open(DDI)); add = []
    # the main house's furniture standing in the atrium goes (it would be moved to other rooms)
    n0 = len(dd)
    dd = [i for i in dd if not (x0 < i['X'] - CX < x1 and y0 < i['Y'] - CY < y1 and F0 - 0.5 < i['Z'] < CEIL)]
    print('atrium: %d furniture doodads taken out' % (n0 - len(dd)))
    # front courtyard: the gate arch at the shore wall, iron fences closing the two open sides, lion statues at the steps
    for sy in (1, -1):
        add.append(place('DuskWoodGate01', -132.6, sy * 5.2, 69.5, 90.0 if sy > 0 else 90.0, 2.5) if sy > 0 else
                   place('DuskWoodGate01', -132.6, sy * 5.2, 69.5, 90.0, 2.5))
        add.append(place('LionStatue', -133.2, sy * 6.0, 75.9, 90.0, 0.16))
    # LionStatue is symmetric about its own x axis and faces its +y: yaw 90 turns both to face down the drive,
    # so the pair is an exact mirror image across it
    for s in (1, -1): add.append(place('LionStatue', -46.5, s * 6.6, 70.3, 90.0, 0.33))
    # the two side fences are mirror images across the drive, each run on until it meets the shore wall
    from shapely.geometry import Polygon, LineString
    isl = Polygon(np.array(json.load(open(os.path.join(HERE, '..', 'island_outline.json')))) - (CX, CY)).buffer(-1.5)
    fences = []
    for s_ in (-1, 1):
        a_ = np.array([-30.0, s_ * 56.0]); d_ = np.array([-54.0, s_ * 40.0]); d_ /= np.linalg.norm(d_)
        hit = LineString([a_, a_ + d_ * 200]).intersection(isl.exterior)
        pts = [np.array(q.coords[0]) for q in getattr(hit, 'geoms', [hit])]
        b_ = min(pts, key=lambda q: np.linalg.norm(q - a_)); fences.append((tuple(a_), tuple(b_)))
    print('fences:', [(np.round(a_, 1).tolist(), np.round(b_, 1).tolist()) for a_, b_ in fences])
    for (ax, ay), (bx, by) in fences:
        L = math.hypot(bx - ax, by - ay); n = int(L // 5.6) + 1; yaw = math.degrees(math.atan2(by - ay, bx - ax)) - 90.0
        for k in range(n + 1):
            t = k / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            add.append(place('GatePost', x, y, 69.6, 0.0, 1.3))
            if k < n: add.append(place('GateSegment03', x, y, 69.6, yaw, 1.29 * L / n / 5.6))
    # atrium: fountain in the bed, bushes, two small trees, candelabras on the gallery
    add.append(place('StormwindFountain01', 91.5, 0.0, F0 + 0.6, 0.0, 0.5))
    for (x, y) in ((89.3, -6.3), (89.3, 6.3), (93.7, -6.3), (93.7, 6.3)): add.append(place('DuskwoodBush03', x, y, F0 + 0.6, 45.0, 0.28))
    for y in (-4.2, 4.2): add.append(place('DuskwoodTree07', 93.8, y, F0 + 0.6, 30.0, 0.09))
    for y in (-9.0, 9.0): add.append(place('CandelabraTall01', 100.6, y, F1, 0.0, 1.2))
    # the hall-side and gallery-side Z of the fence/lion are rough (concept)
    json.dump(dd + add, open(DDO, 'w')); print('concept doodads: %d added' % len(add))

if __name__ == '__main__':
    main()
