import sys, json, struct, pickle, numpy as np
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/content/valemont')
import entrance as E, elevation as EL
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
d = '/tmp/v2/out'; ex = json.load(open(d + '/extras.json'))
ter = E.Terrain(open(d + '/World/Maps/Azeroth/Azeroth_33_49.adt', 'rb').read())
fig, ax = plt.subplots(1, 2, figsize=(17, 8.5), gridspec_kw=dict(width_ratios=[1.5, 1]))
# left: road + drive
Xs = np.linspace(-9620, -9000, 300); Ys = np.linspace(-1200, -840, 180); XX, YY = np.meshgrid(Xs, Ys)
H = ter.h(XX.ravel(), YY.ravel()).reshape(XX.shape); W = ter.w(XX.ravel(), YY.ravel()).reshape(XX.shape)
img = np.where(W > H, 0.0, 1.0)
a = ax[0]; a.contourf(-YY, XX, img, levels=[-.5, .5, 1.5], colors=['#7fb0d8', '#cfe3b5'])
R = json.load(open('entrance_route.json'))
for k in ('road', 'island'): p = np.array(R[k]); a.plot(-p[:, 1], p[:, 0], color='#8a6d48', lw=4)
a.plot([-E.CY, -E.CY], [E.CX - 42, E.CX - 202], color='#8a6d48', lw=4)
for it in ex['added']:
    m = it['model'].lower()
    if 'lamp' in m: a.plot(-it['Y'], it['X'], 'o', color='#e0a020', ms=6, mec='k')
    elif 'tree' in m: a.add_patch(plt.Circle((-it['Y'], it['X']), 5 * it['scale'] / 0.3, color='#2f5a1f', alpha=0.8))
for r in ex['removed']: a.plot(-r['position'][1], r['position'][0], 'x', color='r', ms=10, mew=3)
a.set_aspect(1); a.set_title('Road and drive: lamps (yellow), new trees (green), removed trees (red x)')
a.set_xlabel('east  <-  (-Y)  ->'); a.set_ylabel('north (X)')
# right: the manor footprint and the cleared clutter cells
a = ax[1]; foot = pickle.load(open('/tmp/v2/foot.pkl', 'rb'))
for tx, ty in EL.TILES:
    b = open(d + '/World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty), 'rb').read(); b0 = open('/tmp/v2/out_noextras/World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty), 'rb').read()
    for (o, n), (o0, n0) in zip(E.mcnk_list(b), E.mcnk_list(b0)):
        h = b[o + 8:o + 136]; h0 = b0[o0 + 8:o0 + 136]; wx, wy = struct.unpack_from('<2f', h, 0x68)
        for r in range(8):
            for c in range(8):
                if (h[0x50 + r] >> c) & 1 and not (h0[0x50 + r] >> c) & 1:
                    X0 = wx - r * E.CHUNK / 8 - E.CX; Y0 = wy - c * E.CHUNK / 8 - E.CY
                    a.add_patch(Rectangle((-Y0, X0 - E.CHUNK / 8), E.CHUNK / 8, E.CHUNK / 8, color='#e8b0b0', alpha=0.7))
geoms = getattr(foot, 'geoms', [foot])
for g in geoms:
    p = np.array(g.exterior.coords); a.plot(-p[:, 1], p[:, 0], 'k', lw=1)
    for hole in g.interiors: p = np.array(hole.coords); a.plot(-p[:, 1], p[:, 0], 'k', lw=0.5)
for r in ex['removed']: a.plot(-(r['position'][1] - E.CY), r['position'][0] - E.CX, 'x', color='r', ms=12, mew=3)
for it in ex['added']:
    if 'lamp' not in it['model'].lower() and 'tree' not in it['model'].lower(): a.plot(-(it['Y'] - E.CY), it['X'] - E.CX, 's', color='#7a4a20', ms=3)
a.set_aspect(1); a.set_title('Manor: grass-free cells (pink), removed trees (red x), storage items (brown)')
plt.tight_layout(); plt.savefig('/tmp/v2/extras_plan.png', dpi=75)
