"""Concept only: plan of the main house's indoor garden (atrium) over the current ground-floor walls.
python3 atrium_plan.py <manor dir> <out.png>"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import wmo_geom as G, elevation as EL
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
d, out = sys.argv[1:3]
fig, a = plt.subplots(figsize=(9, 8))
g = G.Group(os.path.join(d, EL.DIRW, 'ValemontManor_001.wmo')); P, M = g.faces()
ok = np.array([len(set(f)) == 3 for f in g.movi]); P = P[ok]
n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / (2 * ar + 1e-9); z = P[:, :, 2]
for t in P[(abs(nz) < 0.2) & (z.min(1) < 77.5) & (z.max(1) > 72.5)]: a.plot(-t[:, 1], t[:, 0], color='#888', lw=.4)
X = lambda y: -y
a.add_patch(Rectangle((X(15.2), 85.8), 30.4, 15.4, fill=False, ec='#6a3d9a', lw=2, ls='--'))
a.add_patch(Rectangle((X(15.2), 97.0), 30.4, 4.2, fc='#c8a878', alpha=.7))
a.text(0, 99.3, 'gallery (upper floor, railing)', ha='center', fontsize=9)
a.add_patch(Rectangle((X(8), 88), 16, 7, fc='#5d8a3c', ec='#666', lw=2))
a.add_patch(Circle((0, 91.5), 2.6, fc='#b8c4cc', ec='#555')); a.text(0, 91.3, 'fountain', ha='center', fontsize=8)
for y in (-4.2, 4.2): a.add_patch(Circle((X(y), 93.8), 1.0, fc='#2f5a1f'))
for s in (1, -1):
    for k in range(20):
        x0 = 86.2 + k * (97 - 86.2) / 20
        a.add_patch(Rectangle((X(s * 14.7) if s > 0 else X(-11.9), x0), 2.8, (97 - 86.2) / 20, fc='#aaa', ec='#777', lw=.3))
    a.annotate('stairs up', (X(s * 13.3), 92), (X(s * 13.3) + s * -6, 83), fontsize=9, ha='center', arrowprops=dict(arrowstyle='->'))
a.text(0, 86.6, 'garden bed', ha='center', fontsize=9, color='#2f5a1f')
a.text(0, 80.5, 'enter from the hall passage', ha='center', fontsize=9); a.annotate('', (0, 85.5), (0, 81.5), arrowprops=dict(arrowstyle='->'))
a.text(X(15.2), 102, 'atrium: open two storeys, timber ceiling + glazed lantern skylight', fontsize=9, color='#6a3d9a')
a.set_xlim(-26, 26); a.set_ylim(76, 106); a.set_aspect(1); a.set_xticks([]); a.set_yticks([])
a.set_title('Main house - indoor garden concept (plan; north up)')
plt.savefig(out, dpi=80, bbox_inches='tight')
