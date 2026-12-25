"""Concept render (2026-12-24): the weapon trails (white swords and daggers, red axes, brown maces) behind every swing,
as Ocarina of Time's, and the shadow arrow / shadow knife that archers and throwers wind up instead of a shadow ball."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/trails.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
BG = '#33402f'
PALE = (0.70, 0.70, 0.74)
WHITE, RED, BROWN = '#ffffff', '#ff3b2f', '#a5692f'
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

def trail(ax, aid, f, weapon, color, span=0.24, n=26):
    t1 = f * dur(aid); z0 = ground(full(aid, t1))
    S = [blade(full(aid, max(0, t1 - span * (1 - k / n))), weapon, z0) for k in range(n + 1)]
    for k in range(n):
        (b0, p0), (b1, p1) = S[k], S[k + 1]
        ax.add_patch(Polygon([b0, b1, p1, p0], closed=True, fc=color, ec='none', antialiased=False, alpha=0.08 + 0.72 * (k / n) ** 1.3, zorder=6))

def head(ax, aid, f, weapon, kind):
    b, t = blade(full(aid, f * dur(aid)), weapon, ground(full(aid, f * dur(aid))))
    if kind == 'axe':
        d = np.subtract(t, b); d = d / np.hypot(*d); q = np.array([-d[1], d[0]]); c = np.array(t) - 0.16 * d
        ax.add_patch(Polygon([c + 0.14 * d, c + 0.30 * q + 0.20 * d, c + 0.30 * q - 0.16 * d, c - 0.10 * d], fc='#c9ced6', ec='#555', zorder=9))
    if kind == 'mace':
        ax.add_patch(Circle(t, 0.13, fc='#8d8f96', ec='#444', zorder=9))

def panel(rect, title, note, aid, f, weapon, color, kind=None):
    ax = fig.add_axes(rect); ax.set_facecolor(BG); ax.set_xlim(-1.9, 1.9); ax.set_ylim(-0.25, 2.75); ax.set_aspect('equal')
    ax.set_xticks([]); ax.set_yticks([]); ax.plot([-1.9, 1.9], [0, 0], color='#6f8562', lw=1.5)
    trail(ax, aid, f, weapon, color); draw_hero(ax, full(aid, f * dur(aid)), yaw=YAW, tint=PALE, weapons=[weapon]); head(ax, aid, f, weapon, kind)
    ax.set_title(title, fontsize=13, fontweight='bold'); ax.text(0, -0.2, note, color='white', ha='center', fontsize=9.5)

fig = plt.figure(figsize=(19, 7.9)); fig.suptitle('Weapon trails and shadow shots (concept)', fontsize=17)
SW, TH, DG = (RIGHT, 1.05, 0.18), (RIGHT, 1.6, 0.30), (RIGHT, 0.62, 0.12)
F = [float(x) for x in os.environ.get('F', '0.40,0.40,0.40,0.42,0.42').split(',')]
w = 0.186
for i, a in enumerate([('Sword: white', 'one-handed and two-handed swords', 17, F[0], SW, WHITE, None),
                       ('Axe: red', 'one-handed and two-handed axes', 17, F[1], SW, RED, 'axe'),
                       ('Mace: brown', 'one-handed and two-handed maces', 17, F[2], SW, BROWN, 'mace'),
                       ('Two-hander', 'a longer blade draws a wider trail', 18, F[3], TH, WHITE, None),
                       ('Dagger: white', 'a thin line along the stab', 85, F[4], DG, WHITE, None)]):
    panel([0.012 + i * 0.197, 0.50, w, 0.38], *a)

def shot(rect, title, note, kind):
    ax = fig.add_axes(rect); ax.set_facecolor('#23262f'); ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title, fontsize=13, fontweight='bold'); ax.text(5, 0.35, note, color='white', ha='center', fontsize=10)
    y = 2.7
    if kind == 'ball':
        for r, al in ((1.25, .15), (1.0, .25), (.75, .5)): ax.add_patch(Circle((6.6, y), r, fc='#7b3fd0', ec='none', alpha=al))
        ax.add_patch(Circle((6.6, y), 0.5, fc='#1a0830', ec='#c79bff', lw=2))
    else:
        for k in range(40):
            x = 0.6 + k * 0.14; ax.add_patch(Circle((x, y + 0.13 * np.sin(k * 0.9)), 0.12 + 0.010 * k, fc='#7b3fd0', ec='none', alpha=0.05 + 0.010 * k))
        for r, al in ((0.55, .12), (0.38, .2)):
            ax.plot([4.6, 8.4], [y, y], color='#9a5cf0', lw=r * 60, alpha=al, solid_capstyle='round')
    if kind == 'arrow':
        ax.plot([4.4, 8.2], [y, y], color='#2a1340', lw=5); ax.plot([4.4, 8.2], [y, y], color='#c79bff', lw=1.2)
        ax.add_patch(Polygon([(8.1, y + .28), (9.0, y), (8.1, y - .28)], fc='#1a0830', ec='#c79bff', lw=1.6, zorder=5))
        for s in (1, -1): ax.add_patch(Polygon([(4.4, y), (3.9, y + .38 * s), (4.6, y + .38 * s), (5.1, y)], fc='#5a2a9a', ec='#c79bff', lw=1))
    if kind == 'knife':
        ax.add_patch(Polygon([(6.0, y + .24), (8.0, y + .20), (8.8, y - .02), (6.0, y - .20)], fc='#1a0830', ec='#c79bff', lw=1.8, zorder=5))
        ax.add_patch(Rectangle((5.8, y - .38), .2, .8, fc='#5a2a9a', ec='#c79bff', zorder=6)); ax.add_patch(Rectangle((4.7, y - .14), 1.1, .3, fc='#3a1d10', ec='#c79bff', zorder=5))
shot([0.012, 0.02, 0.315, 0.40], 'Casters: shadow ball (as now)', 'elites and bosses that cast spells', 'ball')
shot([0.342, 0.02, 0.315, 0.40], 'Archers and gunners: shadow arrow', 'same wind-up, same damage, can be bounced or blocked', 'arrow')
shot([0.672, 0.02, 0.315, 0.40], 'Throwers: shadow knife', 'the same rules as the arrow', 'knife')
fig.savefig(OUT, dpi=80); print(OUT)
