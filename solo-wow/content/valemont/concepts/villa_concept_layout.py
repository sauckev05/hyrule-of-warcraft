"""Concept only (not in game): Castlevania-64-style villa layout for Valemont using WoW assets.
python3 villa_concept_layout.py  -> /tmp/v2/villa_concept_layout.png
Needs /tmp/v2/area.npz (terrain + water sampled from the 4 manor ADTs, see the sampler in the chat log / below)
and /tmp/v2/foot.pkl (manor footprint)."""
import sys, os, json, pickle, random, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import entrance as E, elevation as EL
from scipy import ndimage
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

def sample(d='/tmp/v2/out/World/Maps/Azeroth/Azeroth_%d_%d.adt'):
    Xs = np.linspace(-8690, -9330, 420); Ys = np.linspace(-800, -1300, 330); XX, YY = np.meshgrid(Xs, Ys)
    H = np.full(XX.shape, np.nan); W = np.full(XX.shape, np.nan)
    for (tx, ty) in EL.TILES:
        t = E.Terrain(open(d % (tx, ty), 'rb').read()); xt = (32 - ty) * E.T; yt = (32 - tx) * E.T
        m = (np.floor(32 - YY / E.T) == tx) & (np.floor(32 - XX / E.T) == ty)
        rc = [(xt - XX[m]) / E.UNIT, (yt - YY[m]) / E.UNIT]
        H[m] = ndimage.map_coordinates(t.H, rc, order=1); W[m] = ndimage.map_coordinates(t.W, rc, order=0)
    np.savez('/tmp/v2/area.npz', X=Xs, Y=Ys, H=H, W=W)

if not os.path.exists('/tmp/v2/area.npz'): sample()
z = np.load('/tmp/v2/area.npz'); X, Y, H, W = z['X'], z['Y'], z['H'], z['W']; XX, YY = np.meshgrid(X, Y); water = W > H
fig, a = plt.subplots(figsize=(10, 13))
a.contourf(-YY, XX, np.where(water, 0, 1), levels=[-.5, .5, 1.5], colors=['#8fbadf', '#d6e6c0'])
a.contour(-YY, XX, np.where(water, np.nan, H), levels=np.arange(40, 160, 4), colors='#999', linewidths=0.4)
foot = pickle.load(open('/tmp/v2/foot.pkl', 'rb'))
for g in getattr(foot, 'geoms', [foot]):
    p = np.array(g.exterior.coords); a.fill(-(p[:, 1] + E.CY), p[:, 0] + E.CX, color='#6b5a7a', alpha=.55); a.plot(-(p[:, 1] + E.CY), p[:, 0] + E.CX, 'k', lw=.8)
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'entrance_route.json'))); p = np.array(R['road']); a.plot(-p[:, 1], p[:, 0], color='#8a6d48', lw=3)
a.plot([1040.3, 1040.3], [-9166, -9326], color='#8a6d48', lw=3)
a.add_patch(Rectangle((1000, -9255), 80, 85, fill=False, ec='#222', lw=2, ls='--'))
a.add_patch(Circle((1040.3, -9212), 7, color='#5a87b8'))
for s in (-1, 1): a.plot(1040.3 + s * 10, -9178, '^', color='#555', ms=9)
a.text(1085, -9250, 'Front courtyard:\niron fence + cemetery gate,\nfountain, lion statues,\nsteps up to the doors', fontsize=9, va='bottom')
a.annotate('Grand foyer with a\ndouble staircase\n(main house)', (1040, -9040), (1110, -9005), fontsize=9, color='#301040', arrowprops=dict(arrowstyle='->', color='#301040'))
a.plot([1040.3, 1040.3], [-8995, -8905], color='#7a6a58', lw=6, solid_capstyle='butt'); a.add_patch(Circle((1040.3, -8950), 6, color='#b9ab95', ec='#555'))
a.text(1052, -8958, '2nd bridge (~90 yd):\ntwo spans + small\ngazebo islet mid-moat', fontsize=9)
mx0, mx1, my0, my1 = 980, 1100, -8905, -8810
rng = random.Random(4); NX, NY = 12, 10; cx = (mx1 - mx0) / NX; cy = (my1 - my0) / NY
vis = {(0, 0)}; walls = {(i, j, d) for i in range(NX) for j in range(NY) for d in 'ES'}; st = [(0, 0)]
while st:
    i, j = st[-1]; nb = [(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= i + di < NX and 0 <= j + dj < NY and (i + di, j + dj) not in vis]
    if not nb: st.pop(); continue
    ni, nj = rng.choice(nb); vis.add((ni, nj)); st.append((ni, nj))
    if ni > i: walls.discard((i, j, 'E'))
    elif ni < i: walls.discard((ni, nj, 'E'))
    elif nj > j: walls.discard((i, j, 'S'))
    else: walls.discard((ni, nj, 'S'))
a.add_patch(Rectangle((mx0, my0), mx1 - mx0, my1 - my0, fc='#2f5a1f', alpha=.15))
for i, j, d in walls:
    x0 = mx0 + i * cx; y0 = my0 + j * cy
    if d == 'E' and i < NX - 1: a.plot([x0 + cx, x0 + cx], [y0, y0 + cy], color='#24461a', lw=2)
    if d == 'S' and j < NY - 1: a.plot([x0, x0 + cx], [y0 + cy, y0 + cy], color='#24461a', lw=2)
a.plot([mx0, mx1, mx1, mx0, mx0], [my0, my0, my1, my1, my0], color='#24461a', lw=3)
a.plot([1035, 1045], [my0, my0], color='#d6e6c0', lw=4)
a.add_patch(Rectangle((1040.3 - cx * 1.5, -8857 - cy * 1.5), cx * 3, cy * 3, fc='#d6e6c0', ec='#24461a', lw=2)); a.plot(1040.3, -8857, 's', color='#444', ms=11)
a.text(mx1 + 6, -8880, 'Hedge maze ~120 x 95 yd\n(our own hedge walls,\n5-6 yd tall, solid)\ncentre: Duskwood\nmausoleum, opens at night', fontsize=9)
a.plot(1060, -8796, 's', color='#a00', ms=7); a.annotate('existing animal den\n(left as it is)', (1060, -8796), (1120, -8760), fontsize=8, color='#a00', arrowprops=dict(arrowstyle='->', color='#a00'))
a.set_xlim(820, 1300); a.set_ylim(-9330, -8700); a.set_aspect(1); a.set_xticks([]); a.set_yticks([])
a.set_title('Valemont "villa" idea - concept layout (north up)', fontsize=12)
plt.savefig('/tmp/v2/villa_concept_layout.png', dpi=80, bbox_inches='tight')
