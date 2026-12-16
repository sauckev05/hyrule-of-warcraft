"""Concept render: the fair heavy blow (40057) wind-up on non-humanoid bodies. Needs /tmp/crx/<Model>.txt dumps
(m2_pull get + neli_check, see the handoff). Each model: idle | wind-up held (full red) | the blow."""
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Ellipse
from m2pose import *
L = np.array([0.45, -0.7, 0.55]); L /= np.linalg.norm(L)
_a = np.radians(-30); YAW = np.array([[np.cos(_a), -np.sin(_a), 0], [np.sin(_a), np.cos(_a), 0], [0, 0, 1]])
RED = np.array([1.0, 0.086, 0.063])
ATTS = {}
for ln in open('/tmp/crx/atts.txt'):
    p = ln.split(); ATTS.setdefault(p[0][:-3], {})[int(p[2])] = (int(p[3]), np.array(list(map(float, p[4:7]))))
M = {}
def model(n):
    if n not in M: M[n] = load(f'/tmp/crx/{n}.txt')
    return M[n]
def draw(ax, name, aid, frac, red, hands=False, ring=0, dust=False, xl=None):
    m = model(name); G = pose(m, seq(m, aid), frac); P = skin(m, G) @ YAW.T; F = m['F']
    tri = F[np.argsort(P[F][:, :, 1].mean(1))[::-1]]
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = (0.32 + 0.62 * np.abs(n @ L))[:, None]
    col = sh * ((1 - red) * np.array([0.62, 0.64, 0.70]) + red * RED * 1.25)
    col = np.clip(col + red * 0.10 * np.array([1, 0, 0]), 0, 1)
    gz = P[:, 2].min()
    if ring:
        ax.add_patch(Ellipse((P[:, 0].mean() + ring * 0.25, gz), ring * 2, ring * 0.35, fill=False, ls='--', lw=2, ec='#d8261c'))
    ax.add_collection(PolyCollection(np.stack([P[tri][:, :, 0], P[tri][:, :, 2]], -1), facecolors=col, edgecolors='none'))
    if dust:
        rng = np.random.default_rng(3); cx = P[:, 0].mean() + ring * 0.25
        for k in range(70):
            a = rng.uniform(0, 2 * np.pi); r = ring * rng.uniform(0.3, 1.0)
            ax.add_patch(Ellipse((cx + r * np.cos(a), gz + 0.15 * r * np.sin(a) + rng.uniform(0, ring * 0.12)), ring * 0.18, ring * 0.09, color='#a08a6a', alpha=0.25, lw=0))
    if hands and name in ATTS:
        for hid in (1, 2):
            if hid in ATTS[name]:
                b, pos = ATTS[name][hid]; h = YAW @ (G[b] @ np.r_[pos, 1])[:3]; s = (P[:, 2].max() - gz) * 0.05
                for rr, al, cc in ((4.0, 0.25, '#ff6a00'), (2.6, 0.45, '#ff9a30'), (1.5, 0.8, '#ffe080'), (0.7, 1.0, '#ffffff')):
                    ax.add_patch(Ellipse((h[0], h[2]), s * rr, s * rr, color=cc, alpha=al * red, lw=0, zorder=5))
    ax.plot([-1e3, 1e3], [gz, gz], color='#6f7f62', lw=1.5, zorder=-5)
    return P
ROWS = [
  ('Beasts: rear up or crouch, then strike', [
     ('Bear', 'rears up on its hind legs, slams down', [(118, 0.0, 0), (118, 0.36, 1), (118, 0.62, .45)]),
     ('Wolf', 'crouches low, then pounces', [(16, 0.0, 0), (118, 0.13, 1), (118, 0.30, .45)])]),
  ('Giants, golems, elementals: arms up, then a crushing smash', [
     ('MountainGiant', 'giant: fist drawn back overhead', [(16, 0.0, 0), (16, 0.30, 1), (16, 0.60, .45)]),
     ('GolemStone', 'golem: both arms raised, hands glow', [(16, 0.0, 0), (16, 0.22, 1), (16, 0.45, .45)])]),
  ('Dragons and big monsters: head reared back, then the bite', [
     ('DragonOnyxia', 'dragon: neck pulled up and back', [(16, 0.0, 0), (16, 0.38, 1), (16, 0.58, .45)]),
     ('Raptor', 'basic version (only one attack clip): attack frozen at its pull-back', [(16, 0.0, 0), (16, 0.25, 1), (16, 0.58, .45)])]),
  ('Spiders and scorpions: stinger or front legs raised, then strike', [
     ('Scorpion', 'scorpion: stinger high, claws glow', [(16, 0.0, 0), (118, 0.56, 1), (118, 0.74, .45)]),
     ('Tarantula', 'spider: front legs reared up', [(16, 0.0, 0), (53, 0.70, 1), (16, 0.45, .45)])]),
]
HM = None
def hero(ax, x, z, label):
    global HM
    if HM is None: HM = load('/tmp/hm_dump.txt')
    P = skin(HM, pose(HM, seq(HM, 0), 0.0)) * 1.6; F = HM['F']
    ax.add_collection(PolyCollection(np.stack([x - P[F][:, :, 0], z + P[F][:, :, 2] - P[:, 2].min()], -1), facecolors='#2c4a6e', edgecolors='none', zorder=4))
    ax.annotate('hero: ' + label, (x, z + 1.5), (x, z - 4.5), ha='center', fontsize=9, color='#2c4a6e', weight='bold', arrowprops=dict(arrowstyle='-', color='#2c4a6e', lw=1))
COLS = ['idle', 'wind-up held (1.6 s, full red)', 'the heavy blow']
def row_fig(rows, path, boss=False):
    nc = 3 * max(len(m) for _, m in rows); fig, axs = plt.subplots(len(rows), nc, figsize=(20 * nc / 6, 3.6 * len(rows) if nc == 6 else 4.2), squeeze=False)
    for r, (title, models) in enumerate(rows):
        for k, (name, label, frames) in enumerate(models):
            Ps = []
            for c, (aid, f, red) in enumerate(frames):
                ax = axs[r][k * 3 + c]
                opts = dict(hands=True)
                if boss: opts.update(ring=(0 if c == 0 else 14), dust=(c == 2))
                Ps.append(draw(ax, name, aid, f, red, **opts))
                ax.set_title(COLS[c] if not boss else ['idle', 'roar, wings up (1.6 s, full red) + ground ring', 'stomp: area hit, ground shake'][c], fontsize=9)
            A = np.concatenate(Ps); pad = 0.08 * (A[:, 2].max() - A[:, 2].min())
            x0, x1 = A[:, 0].min() - pad, A[:, 0].max() + pad
            if boss:
                x0, x1 = x0 - 2, x1 + 14
                hero(axs[r][1], A[:, 0].mean() + 3.5 + 14 * 0.25, A[:, 2].min(), 'inside the ring: move!')
                hero(axs[r][2], A[:, 0].mean() + 3.5 + 14 * 0.25 + 16.5, A[:, 2].min(), 'rolled clear')
            for c in range(3):
                ax = axs[r][k * 3 + c]; ax.set_xlim(x0, x1); ax.set_ylim(A[:, 2].min() - pad - (5 if boss else 0), A[:, 2].max() + pad)
                ax.set_aspect('equal'); ax.axis('off')
            axs[r][k * 3 + 1].text(0.5, -0.06, label, transform=axs[r][k * 3 + 1].transAxes, ha='center', va='top', fontsize=10, style='italic')
        fig.text(0.01, 1 - (r + 0.02) / len(rows), title, fontsize=13, weight='bold', va='top')
    fig.tight_layout(rect=(0, 0, 1, 0.985), h_pad=3.2); fig.savefig(path, dpi=70 if nc == 6 else 95); plt.close(fig)
if __name__ == '__main__':
    row_fig(ROWS, '/tmp/crx/heavy_blow_bodies.png')
    m = model('DragonOnyxia')
    BOSS = [('Biggest bosses (optional): area slam, roll or jump clear', [
        ('DragonOnyxia', 'Onyxia: rears up roaring, then stomps; the red ring shows the reach', [(16, 0.0, 0), (74, 0.60, 1), (181, 0.62, .45)])])]
    fig_path = '/tmp/crx/heavy_blow_boss.png'
    import types
    row_fig(BOSS, fig_path, boss=True)
