"""Concept render: Earthbreaker's Kneel Smash (kneel.py hybrid of the hero's kneel and two-handed swing) and the
Ouro-style mound travelling from the hero's front to the end of the strip, its trail fading behind it, hitting
each enemy as it reaches them. Ouro's own mound model is in patch.MPQ, so the dirt here is drawn."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/kneel_smash.png'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneel import *
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle, Ellipse
b = open('/tmp/HumanMale.m2', 'rb').read()
nv, ov = struct.unpack_from('<II', b, 0x4C); v = struct.unpack_from('<10I', b, ov)
gids = [struct.unpack_from('<H', b, v[7] + i * 32)[0] for i in range(v[6])]
KEEP = {0, 5, 101, 201, 301, 401, 501, 702, 1301, 903, 1002, 1102}
SHOW = [i for i, g in enumerate(gids) if g in KEEP]
V = np.concatenate([np.array(subs[i]['V']) for i in SHOW]); offs = np.cumsum([0] + [len(subs[i]['V']) for i in SHOW])
F = np.concatenate([np.array(subs[i]['I']).reshape(-1, 3) + offs[k] for k, i in enumerate(SHOW)])
J = V[:, 5:9].astype(int); W = V[:, 9:13]; hv = np.c_[V[:, :3], np.ones(len(V))]
L = np.array([0.45, -0.75, 0.5]); L /= np.linalg.norm(L)
rng = np.random.default_rng(11)
BLADE = 1.75
D2H = seqs[seq_of(18)]['dur']


def draw_hero(ax, G, xoff, glow=0.0):
    P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    a = np.radians(-30); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Q = P @ R.T; z0 = Q[:, 2].min()
    sx = Q[:, 0] + xoff; sy = Q[:, 2] - z0; depth = Q[:, 1]
    tri = F[np.argsort(-depth[F].mean(1))]
    n = np.cross(Q[tri[:, 1]] - Q[tri[:, 0]], Q[tri[:, 2]] - Q[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.35 + 0.65 * np.clip(np.abs(n @ L), 0, 1)
    ax.add_collection(PolyCollection(np.stack([sx[tri], sy[tri]], -1), facecolors=np.clip(sh[:, None] * np.array([0.62, 0.62, 0.66]), 0, 1), edgecolors='none', zorder=3))
    h = G[HAND_BONE] @ np.r_[HAND_POS, 1]; d = G[HAND_BONE][:3, :3] @ np.array([1., 0, 0])
    hq = R @ h[:3]; dq = R @ d; hq[2] -= z0
    tip = hq + BLADE * dq
    if tip[2] < 0:                               # the blade bites into the ground: cut it at the surface
        tip = hq + dq * (hq[2] / max(1e-6, -dq[2]))
    base_ = hq - 0.3 * dq
    if glow:
        for w, al in ((16, 0.10), (10, 0.18), (6, 0.35)):
            ax.plot([hq[0] + xoff, tip[0] + xoff], [hq[2], tip[2]], color='#ff8a2a', lw=w, alpha=al * glow, solid_capstyle='round', zorder=4)
    ax.plot([hq[0] + xoff, tip[0] + xoff], [hq[2], tip[2]], color='#d8dce2', lw=5, solid_capstyle='round', zorder=5)
    ax.plot([base_[0] + xoff, hq[0] + 0.08 * dq[0] + xoff], [base_[2], hq[2] + 0.08 * dq[2]], color='#6b4a2a', lw=5.5, zorder=6)
    return tip[0] + xoff


def mound(ax, x, w, h, alpha=1.0, z=0.0):
    t = np.linspace(0, np.pi, 24); xs = x + (t / np.pi - 0.5) * w
    ys = z + h * np.sin(t) ** 1.4 * (1 + 0.1 * rng.standard_normal(24))
    ax.fill(np.r_[xs, xs[::-1]], np.r_[ys, np.full(24, z)], color='#8a6a44', alpha=alpha, zorder=2, lw=0)


def dust(ax, x, y, s, alpha=0.35):
    for _ in range(6):
        ax.add_patch(Ellipse((x + rng.uniform(-s, s), y + rng.uniform(0, s)), s * rng.uniform(0.6, 1.2), s * rng.uniform(0.4, 0.8), color='#b59a74', alpha=alpha * rng.uniform(0.5, 1), zorder=1, lw=0))


def rocks(ax, x, y, s, n=8, alpha=1.0):
    for _ in range(n):
        ax.add_patch(Rectangle((x + rng.uniform(-s, s), y + rng.uniform(0, 2.2 * s)), s * 0.12, s * 0.10, angle=rng.uniform(0, 90), color='#5a4630', alpha=alpha, zorder=4))


fig = plt.figure(figsize=(17, 13))
ax = fig.add_axes([0.02, 0.56, 0.96, 0.40])
ax.plot([-1.5, 22], [0, 0], color='#55704a', lw=2, zorder=1)
draw_hero(ax, hybrid(27, 0.0, 18, D2H * 0.31), 0.0, glow=0.7)
ax.text(0.0, -0.45, '1. hold the sword key (Berserker Stance):\nthe two-hander rises overhead and glows\n(50 rage: half, 100 rage: full)', ha='center', va='top', fontsize=9.5)
draw_hero(ax, hybrid(141, 0.0, 18, D2H * 0.50, blend=0.5, stand=27, lean=10), 4.3, glow=0.9)
ax.text(4.3, -0.45, '2. release: he drops to one knee,\nbringing it straight down', ha='center', va='top', fontsize=9.5)
tip = draw_hero(ax, hybrid(141, 0.0, 18, D2H * 0.62, lean=25), 8.6, glow=0.5)
dust(ax, tip, 0.05, 0.55, 0.55); rocks(ax, tip, 0.1, 0.6, 14)
ax.text(8.6, -0.45, '3. KNEEL SMASH: the head or blade\nhits the ground (any two-hander)', ha='center', va='top', fontsize=9.5)
# the mound travelling away, trail fading behind
front = 19.0
for k, x in enumerate(np.arange(tip + 0.8, front, 0.7)):
    a = 0.12 + 0.6 * (x - tip) / (front - tip)
    mound(ax, x, 0.8, 0.12 + 0.12 * a, alpha=a)
mound(ax, front, 1.6, 0.75); dust(ax, front, 0.3, 0.6, 0.5); rocks(ax, front, 0.3, 0.6, 12)
ax.annotate('', xy=(front + 1.3, 1.35), xytext=(tip + 1.0, 1.35), arrowprops=dict(arrowstyle='->', color='#7a4a1a', lw=2))
ax.text((tip + front) / 2 + 0.6, 1.5, "Ouro's burrowing mound starts at his front and travels slowly straight out;\nthe churned ground behind it fades from the back", ha='center', fontsize=9.5, color='#5a3510')
ax.text(front, -0.45, 'the mound', ha='center', va='top', fontsize=9.5)
ax.set_xlim(-1.6, 22); ax.set_ylim(-1.5, 3.0); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Earthbreaker - Kneel Smash (mannequin of the hero body; a two-handed sword shown, a hammer or axe swings the same way)', fontsize=12)
# ---- from above: the full charge's mound over time
LEN, SECS = 16, 1.4
enemies = [(0.4, 3.5), (-0.9, 8.0), (0.6, 13.5), (2.6, 6.0), (-2.9, 11.0)]
for k, t in enumerate([0.25, 0.6, 1.0, 1.4]):
    ax = fig.add_axes([0.03 + k * 0.245, 0.03, 0.22, 0.48])
    y = 1.0 + LEN * t / SECS
    ax.add_patch(Rectangle((-1.5, 0.6), 3.0, LEN, fc='none', ec='#e04a20', lw=1.5, ls='--', zorder=1))
    for yy in np.arange(1.0, y, 0.35):                                # the trail, fading toward the hero
        a = 0.08 + 0.6 * ((yy - 1.0) / max(0.1, y - 1.0)) ** 1.5
        ax.add_patch(Ellipse((0.15 * np.sin(yy * 2.1), yy), 1.6, 0.6, color='#8a6a44', alpha=a, zorder=2, lw=0))
    ax.add_patch(Ellipse((0, y), 2.6, 1.3, color='#6e5234', zorder=3))
    for _ in range(10):
        ax.add_patch(Ellipse((rng.uniform(-1.4, 1.4), y + rng.uniform(-0.9, 0.9)), 0.5, 0.35, color='#b59a74', alpha=0.5, zorder=3, lw=0))
    ax.add_patch(plt.Circle((0, 0), 0.45, color='#4a6a9a', zorder=4))
    for ex, ey in enemies:
        inside = abs(ex) <= 1.5 and 0.6 <= ey <= 0.6 + LEN
        hit = inside and ey <= y
        ax.add_patch(plt.Circle((ex, ey), 0.4, color='#c0302a' if hit else ('#e8a0a0' if inside else '#999'), zorder=5))
        lbl = 'hit' if hit else ('not yet' if inside else 'safe')
        ax.text(ex + 0.55, ey, lbl, fontsize=8, va='center', color='#802020' if hit else '#666')
    ax.text(0, -0.9, 'hero', ha='center', va='top', fontsize=9)
    ax.set_xlim(-4.2, 4.2); ax.set_ylim(-2, 17.6); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('%.2g s after the smash' % t + ('\n(full charge: 16 yd in about 1.4 s)' if k == 0 else '') +
                 ('\nthe end: the trail fades out' if k == 3 else ''), fontsize=10)
fig.text(0.5, 0.005, 'Each enemy is hit when the mound reaches it. Half charge (50-99 rage): 10 yd, +25% critical damage for 10 s. '
         'Full charge (100 rage): 16 yd, +50% critical damage for 10 s.', ha='center', fontsize=10.5)
fig.savefig(OUT, dpi=80)
