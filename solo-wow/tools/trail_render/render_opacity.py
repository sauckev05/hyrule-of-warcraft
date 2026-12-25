"""Concept render (2026-12-24): how solid the weapon trails are at the blade - 82% (as first installed: too bright), 40% and
25% - drawn as the client draws them (strongest at the blade, fading evenly to nothing), by day and by night.
Usage: render_opacity.py <out.png>"""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/opacity.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
YAW = -35

def blade(G, w, z0):
    (bone, pos), length, _ = w
    a = np.radians(YAW); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    h = R @ (G[bone] @ np.r_[pos, 1])[:3]; d = R @ (G[bone][:3, :3] @ np.array([1., 0, 0]))
    p = lambda k: ((h + k * d)[0], (h + k * d)[2] - z0)
    return p(length * 0.35), p(length)

def ground(G):
    P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    return P[:, 2].min()

def panel(ax, bg, tint, weapon, color, kind, peak, n=26, span=0.24, aid=17, f=0.40):
    ax.set_facecolor(bg); ax.set_xlim(-1.75, 1.75); ax.set_ylim(-0.15, 2.65); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    ax.plot([-1.75, 1.75], [0, 0], color='#6f8562', lw=1.2, alpha=.6)
    t1 = f * dur(aid); z0 = ground(full(aid, t1))
    S = [blade(full(aid, max(0, t1 - span * (1 - k / n))), weapon, z0) for k in range(n + 1)]
    for k in range(n):
        (b0, p0), (b1, p1) = S[k], S[k + 1]
        ax.add_patch(Polygon([b0, b1, p1, p0], closed=True, fc=color, ec='none', antialiased=False, alpha=peak * (k + 1) / n, zorder=6))
    draw_hero(ax, full(aid, t1), yaw=YAW, tint=tint, weapons=[weapon])
    b, t = S[-1]; d = np.subtract(t, b); d = d / np.hypot(*d); q = np.array([-d[1], d[0]]); c = np.array(t) - 0.16 * d
    if kind == 'axe': ax.add_patch(Polygon([c + 0.14 * d, c + 0.30 * q + 0.20 * d, c + 0.30 * q - 0.16 * d, c - 0.10 * d], fc='#c9ced6', ec='#555', zorder=9))
    if kind == 'mace': ax.add_patch(Circle(t, 0.13, fc='#8d8f96', ec='#444', zorder=9))

SW = (RIGHT, 1.05, 0.18)
ROWS = [('Now: 82%', 0.82), ('A: 40% (my pick)', 0.40), ('B: 25%', 0.25)]
COLS = [('Sword, day', '#5d7a4c', (.70, .70, .74), '#ffffff', None), ('Axe, day', '#5d7a4c', (.70, .70, .74), '#ff2e24', 'axe'),
        ('Mace, day', '#5d7a4c', (.70, .70, .74), '#b06c30', 'mace'), ('Sword, night', '#161b26', (.36, .38, .46), '#ffffff', None)]
fig, ax = plt.subplots(3, 4, figsize=(15, 9.6)); fig.suptitle('How see-through the weapon trails are (concept)', fontsize=17)
for r, (name, peak) in enumerate(ROWS):
    for c, (title, bg, tint, color, kind) in enumerate(COLS):
        panel(ax[r, c], bg, tint, SW, color, kind, peak)
        if r == 0: ax[r, c].set_title(title, fontsize=13)
    ax[r, 0].set_ylabel(name, fontsize=14, fontweight='bold')
fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(OUT, dpi=80); print(OUT)
