"""Concept render for Earthbreaker (Berserker Stance's charged attack): the hero's real Special2H frames
(human male mannequin, ../jump_attack_render/pose.py: /tmp/hm_dump.txt from neli_check) with a two-hander, the
Ouro-style rumbling strip drawn in front, and the two hit areas to scale from above. Ouro's own mound model is in
patch.MPQ (not reachable here), so the dirt is drawn."""
import numpy as np, sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/earthbreaker.png'
sys.argv = ['x', 'none']
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, '..', 'jump_attack_render'))
exec(open('pose.py').read().split("if __name__=='__main__':")[0])
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle, Ellipse
import struct
b = open('/tmp/HumanMale.m2', 'rb').read()
nv, ov = struct.unpack_from('<II', b, 0x4C); v = struct.unpack_from('<10I', b, ov)
gids = [struct.unpack_from('<H', b, v[7] + i * 32)[0] for i in range(v[6])]
KEEP = {0, 5, 101, 201, 301, 401, 501, 702, 1301, 903, 1002, 1102}
SHOW = [i for i, g in enumerate(gids) if g in KEEP]
si = seq_of(58); dur = seqs[si]['dur']          # Special2H, the overhead chop
V = np.concatenate([np.array(subs[i]['V']) for i in SHOW]); offs = np.cumsum([0] + [len(subs[i]['V']) for i in SHOW])
F = np.concatenate([np.array(subs[i]['I']).reshape(-1, 3) + offs[k] for k, i in enumerate(SHOW)])
J = V[:, 5:9].astype(int); W = V[:, 9:13]; hv = np.c_[V[:, :3], np.ones(len(V))]
L = np.array([0.45, -0.75, 0.5]); L /= np.linalg.norm(L)
rng = np.random.default_rng(7)
BLADE = 1.55                                      # a two-hander


def draw_hero(ax, frac, xoff, glow=0.0):
    G = pose(si, dur * frac); P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    a = np.radians(-30); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Q = P @ R.T
    sx = Q[:, 0] + xoff; sy = Q[:, 2]; depth = Q[:, 1]
    tri = F[np.argsort(-depth[F].mean(1))]
    n = np.cross(Q[tri[:, 1]] - Q[tri[:, 0]], Q[tri[:, 2]] - Q[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.35 + 0.65 * np.clip(np.abs(n @ L), 0, 1)
    ax.add_collection(PolyCollection(np.stack([sx[tri], sy[tri]], -1), facecolors=np.clip(sh[:, None] * np.array([0.62, 0.62, 0.66]), 0, 1), edgecolors='none', zorder=3))
    h = G[HAND_BONE] @ np.r_[HAND_POS, 1]; d = G[HAND_BONE][:3, :3] @ np.array([1., 0, 0])
    hq = R @ h[:3]; dq = R @ d; tip = hq + BLADE * dq; base_ = hq - 0.3 * dq
    if glow:
        for w, al in ((16, 0.10), (10, 0.18), (6, 0.35)):
            ax.plot([hq[0] + xoff, tip[0] + xoff], [hq[2], tip[2]], color='#ff8a2a', lw=w, alpha=al * glow, solid_capstyle='round', zorder=4)
    ax.plot([hq[0] + xoff, tip[0] + xoff], [hq[2], tip[2]], color='#d8dce2', lw=5, solid_capstyle='round', zorder=5)
    ax.plot([base_[0] + xoff, hq[0] + 0.08 * dq[0] + xoff], [base_[2], hq[2] + 0.08 * dq[2]], color='#6b4a2a', lw=5.5, zorder=6)
    return tip[0] + xoff


def mound(ax, x, w, h, z=0.0, alpha=1.0):
    t = np.linspace(0, np.pi, 24); xs = x + (t / np.pi - 0.5) * w
    ys = z + h * np.sin(t) ** 1.4 * (1 + 0.12 * rng.standard_normal(24))
    ax.fill(np.r_[xs, xs[::-1]], np.r_[ys, np.full(24, z)], color='#8a6a44', alpha=alpha, zorder=2, lw=0)
    for _ in range(4):
        ax.add_patch(Ellipse((x + rng.uniform(-w / 2, w / 2), z + h * rng.uniform(0.2, 0.9)), w * 0.18, h * 0.22, color='#6e5234', alpha=alpha, zorder=2))


def dust(ax, x, y, s, alpha=0.35):
    for _ in range(6):
        ax.add_patch(Ellipse((x + rng.uniform(-s, s), y + rng.uniform(0, s)), s * rng.uniform(0.6, 1.2), s * rng.uniform(0.4, 0.8), color='#b59a74', alpha=alpha * rng.uniform(0.5, 1), zorder=1, lw=0))


def rocks(ax, x, y, s, n=8):
    for _ in range(n):
        ax.add_patch(Rectangle((x + rng.uniform(-s, s), y + rng.uniform(0, 2.2 * s)), s * 0.12, s * 0.10, angle=rng.uniform(0, 90), color='#5a4630', zorder=4))


fig = plt.figure(figsize=(17, 11))
# ---- side view: hold, wind-up, slam
ax = fig.add_axes([0.02, 0.52, 0.96, 0.44])
ax.plot([-1.5, 21], [0, 0], color='#55704a', lw=2, zorder=1)
draw_hero(ax, 0.18, 0.0, glow=0.5)
ax.text(0.0, -0.55, '1. hold the sword key (Berserker Stance)\nthe hero gathers, the two-hander glows\n(50 rage: half, 100 rage: full)', ha='center', va='top', fontsize=9.5)
draw_hero(ax, 0.40, 4.4, glow=1.0)
ax.text(4.4, -0.55, '2. release: he leaps,\nweapon high overhead', ha='center', va='top', fontsize=9.5)
tipx = draw_hero(ax, 0.72, 8.8, glow=0.6)
ax.text(8.8, -0.55, '3. EARTHBREAKER: the slam\nbreaks the ground in front', ha='center', va='top', fontsize=9.5)
# the rumble running forward from the slam
x0 = tipx + 0.1
dust(ax, x0, 0.05, 0.5, 0.5); rocks(ax, x0, 0.1, 0.6, 12)
for k, x in enumerate(np.arange(x0 + 0.6, 20.5, 1.05)):
    mound(ax, x, 0.95, 0.35 + 0.12 * np.sin(k * 1.7), alpha=max(0.35, 1 - k * 0.04))
    dust(ax, x, 0.25, 0.35, 0.25); rocks(ax, x, 0.2, 0.35, 3)
ax.annotate('', xy=(20.8, 1.1), xytext=(x0 + 0.5, 1.1), arrowprops=dict(arrowstyle='->', color='#7a4a1a', lw=2))
ax.text((x0 + 20.8) / 2, 1.25, "Ouro-style rumble runs along the ground: mounds of churning dirt, rocks, dust and a ground shake\n(the game uses Ouro's real burrowing mound model)", ha='center', fontsize=9.5, color='#5a3510')
ax.set_xlim(-1.6, 21.2); ax.set_ylim(-1.5, 3.3); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Earthbreaker: Berserker Stance charged attack (two-hander) - mannequin of the hero body', fontsize=12)
# ---- top views: half and full
for k, (title, length, buff, col) in enumerate([('HALF (50-99 rage)', 10, '+25% critical damage for 10 s', '#e0a030'),
                                                 ('FULL (100 rage)', 16, '+50% critical damage for 10 s', '#e04a20')]):
    ax = fig.add_axes([0.06 + k * 0.48, 0.03, 0.42, 0.44])
    ax.add_patch(Rectangle((-1.5, 0.6), 3.0, length, fc=col, alpha=0.18, ec=col, lw=2.5, zorder=1))
    for y in np.arange(1.2, 0.6 + length, 0.9):
        ax.add_patch(Ellipse((rng.uniform(-0.6, 0.6), y), rng.uniform(0.9, 1.6), 0.65, color='#8a6a44', alpha=0.85, zorder=2))
        ax.plot([rng.uniform(-1.3, 1.3) for _ in range(3)], [y - 0.4, y, y + 0.4], color='#4a3a26', lw=1, zorder=3)
    ax.add_patch(plt.Circle((0, 0), 0.45, color='#4a6a9a', zorder=4))
    ax.annotate('', xy=(0, 0.9), xytext=(0, 0.1), arrowprops=dict(arrowstyle='->', color='white', lw=2), zorder=5)
    ax.text(0, -0.9, 'hero', ha='center', va='top', fontsize=9)
    for (ex, ey, hit) in [(0.4, 4, 1), (-0.9, 8.5, 1), (2.6, 5, 0), (0.2, 12.5, length > 12), (-2.8, 9, 0), (0.6, 15, length > 15)]:
        ax.add_patch(plt.Circle((ex, ey), 0.38, color='#c0302a' if hit else '#999', zorder=5))
        ax.text(ex + 0.5, ey, 'hit' if hit else 'safe', fontsize=8, va='center', color='#802020' if hit else '#666')
    ax.annotate('', xy=(2.0, 0.6), xytext=(2.0, 0.6 + length), arrowprops=dict(arrowstyle='<->', color='#333'))
    ax.text(2.2, 0.6 + length / 2, '%d yd' % length, fontsize=10, va='center')
    ax.annotate('', xy=(-1.5, 0.6 + length + 0.6), xytext=(1.5, 0.6 + length + 0.6), arrowprops=dict(arrowstyle='<->', color='#333'))
    ax.text(0, 0.6 + length + 0.9, '3 yd', ha='center', fontsize=10)
    ax.set_xlim(-4.5, 4.5); ax.set_ylim(-2, 18.5); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('%s from above\n%s (Berserk Fury)' % (title, buff), fontsize=11, color=col)
fig.savefig(OUT, dpi=80)
