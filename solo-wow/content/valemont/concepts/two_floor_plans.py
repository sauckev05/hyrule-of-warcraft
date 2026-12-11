"""Concept only: two-floor room plan for every Valemont building, keeping the outer shells.
python3 two_floor_plans.py <out.png>   (needs /tmp/v2/group_feet.pkl: each building's footprint, local coords)
Plot: north up (local +x), east right (local -y)."""
import sys, pickle, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
from shapely.geometry import box, Polygon
F = pickle.load(open('/tmp/v2/group_feet.pkl', 'rb'))
def R(x0, x1, y0, y1): return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
def circ(x, y, r): from shapely.geometry import Point; return Point(x, y).buffer(r)
# (building group, name, shape, colour, note)   - the shape is clipped to the building's shell
HALL = R(-32, 32, -32, 32)
GROUND = [
    (0, 'Grand foyer\n(two storeys)', R(-29, 26, -14, 14), '#e8d9b0'),
    (0, 'Cloakroom /\nguard room', R(-32, -5, 14, 32), '#d8e4c8'), (0, 'Dining room', R(5, 32, 14, 32), '#f0c8a8'),
    (0, 'Servants\'\nhall', R(-32, -5, -14, -32), '#d8e4c8'), (0, 'Kitchen', R(5, 32, -14, -32), '#f0c8a8'),
    (0, '', R(-5, 5, 14, 32), '#ddd'), (0, '', R(-5, 5, -14, -32), '#ddd'),
    (1, 'Portrait\ngallery hall', R(44, 82, -24, 24), '#c8d8f0'),
    (1, 'INDOOR GARDEN\n(two storeys)', R(84, 103, -18, 18), '#9fd27f'),
    (1, '', R(82, 108, 18, 24), '#c8d8f0'), (1, '', R(82, 108, -18, -24), '#c8d8f0'), (1, '', R(103, 108, -18, 18), '#c8d8f0'),
    (2, 'Parlour', R(-23, 4, -49, -83), '#f0d0e0'), (2, 'Stair hall', R(4, 23, -49, -83), '#ddd'),
    (2, 'Storage room\n(kept)', R(-23, 23, -83, -101), '#d8c8b0'),
    (3, 'Library\n(round, spiral stair)', R(-29, 29, 34, 92), '#e0c8f0'),
    (4, 'Stalls &\ntack room', R(-68, -44, -17, -43), '#e8e0c0'),
    (5, 'Glasshouse\ngarden', R(30, 54, -89, -111), '#c8f0c8'),
    (6, 'Chapel', R(91, 119, 50, 75), '#d0d0d8'),
]
UPPER = [
    (0, 'Gallery round\nthe foyer', R(-29, 26, -14, 14).difference(R(-20, 20, -10, 10)), '#e8d9b0'),
    (0, '(open to\nthe foyer)', R(-20, 20, -10, 10), '#ffffff'),
    (0, 'Music room', R(-32, -5, 14, 32), '#f0d0e0'), (0, 'Study', R(5, 32, 14, 32), '#c8d8f0'),
    (0, 'Guest\nbedroom', R(-32, -5, -14, -32), '#f0e0c0'), (0, 'Guest\nbedroom', R(5, 32, -14, -32), '#f0e0c0'),
    (0, '', R(-5, 5, 14, 32), '#ddd'), (0, '', R(-5, 5, -14, -32), '#ddd'),
    (1, 'Master\nbedroom', R(44, 64, -24, 24), '#f0e0c0'), (1, 'Library', R(64, 82, -24, 24), '#e0c8f0'),
    (1, 'Gallery round\nthe garden', R(82, 108, -24, 24).difference(R(86, 101, -15, 15)), '#e8d9b0'),
    (1, '(open to\nthe garden)', R(86, 101, -15, 15), '#ffffff'),
    (2, 'Guest\nbedrooms', R(-23, 4, -49, -80), '#f0e0c0'), (2, 'Landing &\ngallery', R(4, 23, -49, -80), '#ddd'),
    (2, "Neli's bedroom\n(kept in place)", R(-23, 23, -80, -101), '#f8c8d8'),
    (3, 'Observatory /\nstudy, balconies', R(-29, 29, 34, 92), '#c8d8f0'),
    (4, 'Hayloft', R(-68, -44, -17, -43), '#f0e8b0'),
    (5, 'Walkway under\nthe glass roof', R(30, 54, -89, -111).difference(R(34, 50, -93, -107)), '#c8f0c8'),
    (6, 'Crypt\n(below ground)', R(91, 119, 50, 75), '#a8a8b8'),
]
STAIRS = {  # (x0, x1, y0, y1) local, both plans
    'g': [R(-18, 2, 10, 13.5), R(-18, 2, -10, -13.5), R(86.2, 97, 11.9, 14.7), R(86.2, 97, -11.9, -14.7), R(11, 15.5, -77, -89)],
}
fig, axs = plt.subplots(1, 2, figsize=(22, 10.2))
for ax, rooms, title in ((axs[0], GROUND, 'GROUND FLOOR'), (axs[1], UPPER, 'UPPER FLOOR')):
    for gi, f in F.items():
        for g in getattr(f, 'geoms', [f]):
            p = np.array(g.exterior.coords); ax.plot(-p[:, 1], p[:, 0], color='#333', lw=1.4)
    for gi, name, shp, col in rooms:
        s = shp.intersection(F[gi].buffer(-0.6)) if gi != 0 else shp.intersection(F[0].buffer(-0.6)).intersection(HALL)
        for q in getattr(s, 'geoms', [s]):
            if q.geom_type != 'Polygon' or q.area < 1: continue
            p = np.array(q.exterior.coords); ax.add_patch(MP(np.c_[-p[:, 1], p[:, 0]], fc=col, ec='#555', lw=0.8))
        if name:
            c = shp.intersection(F[gi]).representative_point() if not name.startswith('(') else shp.centroid
            ax.text(-c.y, c.x, name, ha='center', va='center', fontsize=8.5)
    for st in STAIRS['g']:
        p = np.array(st.exterior.coords); ax.add_patch(MP(np.c_[-p[:, 1], p[:, 0]], fc='none', ec='#333', hatch='----', lw=0.6))
    ax.text(-58, -72, 'Pond & flower\ngarden (outside,\nkept)', ha='center', va='center', fontsize=8.5, color='#2f5a1f')
    ax.text(-75, 63, 'Round stone\ncourtyard\n(outside, kept)', ha='center', va='center', fontsize=8.5, color='#555')
    ax.set_aspect(1); ax.set_xlim(-112, 112); ax.set_ylim(-75, 125); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title, fontsize=14)
    ax.annotate('front door', (0, -30), (0, -55), ha='center', fontsize=9, arrowprops=dict(arrowstyle='->'))
axs[0].text(-110, -72, 'Hatched = stairs. Grey strips = corridors/passages. Outer walls and roofs stay; insides are rebuilt.', fontsize=9)
fig.suptitle('Valemont Manor rebuilt on two floors - room plan concept (north up)', fontsize=15, y=0.97)
plt.savefig(sys.argv[1], dpi=70, bbox_inches='tight')
