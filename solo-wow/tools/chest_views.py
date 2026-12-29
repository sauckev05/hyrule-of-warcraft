"""A look at each hidden chest's place before it goes in the game: a slice of the walls around it, seen from above and from the side, from the
server's collision models. chest_views.py <server data> <out.png>  (reads content/card_chest_places.json)"""
import json, math, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import true_floor as TF, vmap_things as VT
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
D, OUT = sys.argv[1:3]; L = json.load(open(os.path.join(H, '../content/card_chest_places.json'))); S = {}
def cut(W, axis, v):                                        # the lines where a flat cut meets the triangles
    d = W[:, :, axis] - v; keep = (d.min(1) < 0) & (d.max(1) > 0); W, d = W[keep], d[keep]; out = []; o = [i for i in range(3) if i != axis]
    for t, e in zip(W, d):
        p = [t[i] + (t[j] - t[i]) * (e[i] / (e[i] - e[j])) for i, j in ((0, 1), (1, 2), (2, 0)) if e[i] * e[j] < 0]
        if len(p) == 2: out.append([p[0][o], p[1][o]])
    return out
fig, ax = plt.subplots(4, 8, figsize=(40, 20)); ax = ax.reshape(-1)
for k, c in enumerate(L):
    m, x, y, z, o = c['map'], c['x'], c['y'], c['z'], c['o']; S.setdefault(m, VT.things(os.path.join(D, 'vmaps'), m)); R = 16; A, B = ax[2 * k], ax[2 * k + 1]
    for t in S[m]:
        if not all(t['lo'][i] - R <= (x, y, z)[i] <= t['hi'][i] + R for i in range(3)): continue
        n = t['name'].rstrip('\0')
        if not os.path.exists(os.path.join(D, 'vmaps', n + '.vmo')): continue
        W = TF._world(t, TF.model(D, n)); W = W[(abs(W.mean(1) - (x, y, z)) < 60).all(1)]
        for h, col in ((.4, 'k'), (2.2, '.7')): A.add_collection(LineCollection(cut(W, 2, z + h), colors=col, lw=1))
        B.add_collection(LineCollection(cut(W, 1, y), colors='k', lw=1))
    xs = np.linspace(x - R, x + R, 65)
    try: B.plot(xs, [TF.terrain(D, m, q, y) or np.nan for q in xs], 'g-', lw=1)
    except SystemExit: pass
    cs, sn = math.cos(o), math.sin(o); q = np.array([(-.66, -.85), (.66, -.85), (.66, .85), (-.66, .85), (-.66, -.85)]); A.fill(x + q[:, 0] * cs - q[:, 1] * sn, y + q[:, 0] * sn + q[:, 1] * cs, color='purple'); A.plot([x, x + 3 * cs], [y, y + 3 * sn], 'm-'); B.add_patch(plt.Rectangle((x - .8, z), 1.6, 1.3, color='purple'))
    A.set_xlim(x - R, x + R); A.set_ylim(y - R, y + R); B.set_xlim(x - R, x + R); B.set_ylim(z - 6, z + 16); A.set_title(c['card'] + ' above', fontsize=18); B.set_title('side', fontsize=18); A.set_aspect('equal')
plt.tight_layout(); plt.savefig(OUT, dpi=42)
