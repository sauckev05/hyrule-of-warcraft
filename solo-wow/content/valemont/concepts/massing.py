"""Concept only: a cut-away "doll's house" model of the two-floor room plan, for renders.
python3 massing.py <manor dir> <out dir: G and U cut-away copies> <massing.json>
Rooms come from two_floor_plans.py (GROUND / UPPER); the renderer cuts the shells (mass_hook.py, CUT env)."""
import sys, os, json, shutil, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import wmo_geom as G, elevation as EL
src = open(os.path.join(HERE, 'two_floor_plans.py')).read(); src = src[:src.index('fig, axs')]
ns = {}; exec(compile(src.replace("import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt", ''), 'plan', 'exec'), ns)
GROUND, UPPER, F, R, HALL = ns['GROUND'], ns['UPPER'], ns['F'], ns['R'], ns['HALL']
LEV = {0: (70.3, 78.5), 1: (72.2, 78.8), 2: (70.04, 77.71), 3: (70.4, 80.6), 4: (70.0, 75.5), 5: (70.0, 77.0), 6: (70.0, 70.0)}
VOIDS = {0: R(-20, 20, -10, 10), 1: R(86, 101, -15, 15)}
SRC, OUT, JS = sys.argv[1:4]

def polys(gi, shp):
    s = shp.intersection(F[gi].buffer(-0.6)); s = s.intersection(HALL) if gi == 0 else s
    return [dict(ext=np.array(q.exterior.coords)[:-1].tolist(), holes=[np.array(h.coords)[:-1].tolist() for h in q.interiors])
            for q in getattr(s, 'geoms', [s]) if q.geom_type == 'Polygon' and q.area > 1]

def cut(view):
    d = os.path.join(OUT, view)
    if os.path.exists(d): shutil.rmtree(d)
    shutil.copytree(SRC, d)
    for gi in range(7):
        p = os.path.join(d, EL.DIRW, 'ValemontManor_%03d.wmo' % gi); g = G.Group(p); P, M = g.faces()
        m = np.zeros(len(P), bool)          # the shells are cut in the renderer (bisect), here only the voids are opened
        if view == 'U':   # drop old floors inside the planned voids and everything under the upper floor that pokes up
            for vi, v in VOIDS.items():
                if vi != gi: continue
                x0, y0, x1, y1 = v.bounds
                inside = (P[:, :, 0].min(1) > x0) & (P[:, :, 0].max(1) < x1) & (P[:, :, 1].min(1) > y0) & (P[:, :, 1].max(1) < y1)
                m |= inside & (P[:, :, 2].min(1) > LEVEL0(gi) + 0.4)
        g.remove(m); g.save(p)
    print(view, 'cut')

LEVEL0 = lambda gi: LEV[gi][0]

def stairs():
    S = []
    def flight(x0, x1, ya, yb, z0, z1, n=20):
        r = (x1 - x0) / n
        for k in range(n): S.append([x0 + k * r, x0 + (k + 1) * r + 0.02, ya, yb, z0, z0 + (k + 1) * (z1 - z0) / n])
    for s in (1, -1): flight(-18, 2, s * 10.2, s * 13.5, *LEV[0])          # hall twin stairs
    for s in (1, -1): flight(86.2, 97, s * 11.9, s * 14.7, *LEV[1])        # main house twin stairs
    flight(11, 15.5, -77, -89, *LEV[2], n=16) if False else None
    for k in range(16):                                                     # Neli's wing: the existing stair line
        y0 = -77 - k * 12 / 16; S.append([11, 15.5, y0 - 12 / 16, y0, LEV[2][0], LEV[2][0] + (k + 1) * (LEV[2][1] - LEV[2][0]) / 16])
    for k in range(28):                                                     # tower: spiral round the centre
        a0 = k * 2 * math.pi / 14; c = (0.0, 63.0); r0, r1 = 2.0, 6.0
        S.append(dict(spiral=True, c=c, a=a0, r0=r0, r1=r1, z=LEV[3][0] + (k + 1) * (LEV[3][1] - LEV[3][0]) / 28))
    return S

def main():
    cut('G'); cut('U')
    out = dict(rooms={'G': [], 'U': []}, stairs=stairs(), voids={str(k): list(v.bounds) for k, v in VOIDS.items()})
    for view, rooms in (('G', GROUND), ('U', UPPER)):
        for gi, name, shp, col in rooms:
            if name.startswith('('): continue
            z = LEV[gi][0 if view == 'G' else 1]
            if view == 'U' and gi == 6: z = LEV[6][0] - 0.0
            ps = polys(gi, shp)
            if not ps: continue
            lab = shp.intersection(F[gi]).representative_point()
            out['rooms'][view].append(dict(g=gi, name=name, col=col, z=z, polys=ps, lab=[lab.x, lab.y]))
        if view == 'U':   # what shows through the voids: the floors below
            for gi, name, shp, col in GROUND:
                if gi in VOIDS and shp.intersects(VOIDS[gi]) and ('foyer' in name or 'GARDEN' in name):
                    out['rooms']['U'].append(dict(g=gi, name='', col=col, z=LEV[gi][0], polys=polys(gi, shp.intersection(VOIDS[gi])), lab=None))
    json.dump(out, open(JS, 'w')); print({k: len(v) for k, v in out['rooms'].items()}, len(out['stairs']), 'stair pieces')

if __name__ == '__main__':
    main()
