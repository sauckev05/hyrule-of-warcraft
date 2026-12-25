"""Concept render (2026-12-25): the dual-wield combo. Swing 1 the right hand's slash (Attack1H, 17), swing 2 the left hand's
(AttackOff, 87) instead of the right hand's second slash, swing 3 a finishing blow with both weapons: A the Cross Cut (a new
clip: 17's right arm and its mirror image over 17's lunge, the spine's twist mostly taken out), B both weapons overhead and
down (Special2H, 58), C the spin of today (Special1H, 57).
Usage: render_dual_combo.py <out.png>   (needs /tmp/HumanMale.m2 and /tmp/hm_dump.txt, as key2_render/hero.py)"""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/dw/combo.png'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'key2_render')); sys.argv = [sys.argv[0]]
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

def clip(aid, v=0): return [i for i, s in enumerate(seqs) if s['aid'] == aid][v]
def sub(root):
    s = set()
    for i, (p, _) in enumerate(bones):
        if i == root or p in s: s.add(i)
    return s
RA, LA, UP = sub(50), sub(49), sub(20)              # the right arm, the left arm, the spine and up
PIV = np.array([p for _, p in bones]); MIRROR = np.diag([1., -1., 1., 1.])
def depth(i):
    n = 0
    while i >= 0: n += 1; i = bones[i][0]
    return n
PAIR = {i: min(RA, key=lambda j: np.linalg.norm(PIV[j] * [1, -1, 1] - PIV[i]) + (0 if depth(j) == depth(i) else 9)) for i in LA}
SLASH = clip(17)
def rot(i, t):
    M = np.eye(4); M[:3, :3] = qm(*samp(seqs[SLASH]['R'].get(i), t, [0, 0, 0, 1])); return M
def cross(t, lag=0.04, twist=0.35):
    """both weapons at once, the left a moment behind the right so the arms pass each other"""
    G = []
    for i, (par, p) in enumerate(bones):
        if i in LA: M = T(p) @ MIRROR @ rot(PAIR[i], max(0, t - lag)) @ MIRROR @ T(-p)
        elif i in (20, 22):
            R = rot(i, t); w = (1 + twist) / 2; u, _, v = np.linalg.svd((w * R + (1 - w) * (MIRROR @ R @ MIRROR))[:3, :3])
            M = np.eye(4); M[:3, :3] = u @ v; M = T(p) @ M @ T(-p)
        else: M = local(seqs[SLASH], i, t)
        G.append(G[par] @ M if par >= 0 else M)
    return np.array(G)

def points(G, w, yaw):
    (bone, pos), length, _ = w
    a = np.radians(yaw); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    h = R @ (G[bone] @ np.r_[pos, 1])[:3]; d = R @ (G[bone][:3, :3] @ np.array([1., 0, 0]))
    P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    z0 = P[:, 2].min(); f = lambda k: ((h + k * d)[0], (h + k * d)[2] - z0)
    return f(length * .35), f(length)

def panel(ax, fn, t, hands, title, yaw=-35, trail=0.0, n=30):
    ax.set_facecolor('#4b5f40'); ax.set_xlim(-2, 2); ax.set_ylim(-.15, 3.05); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    ax.plot([-2, 2], [0, 0], color='#6f8562', lw=1.2)
    for k, w in enumerate(DUAL):
        if trail and hands & (1 << k):
            Q = [points(fn(max(0, t - trail * (1 - i / n))), w, yaw) for i in range(n + 1)]
            for i in range(n):
                (b0, p0), (b1, p1) = Q[i], Q[i + 1]
                ax.add_patch(Polygon([b0, b1, p1, p0], closed=True, fc='white', ec='none', antialiased=False, alpha=.55 * (i + 1) / n, zorder=6))
    draw_hero(ax, fn(t), yaw=yaw, tint=(.72, .72, .76), weapons=DUAL); ax.set_title(title, fontsize=11)

R1 = lambda t: pose(clip(17, 0), t); L1 = lambda t: pose(clip(87), t); R2 = lambda t: pose(clip(17, 1), t)
SMASH = lambda t: pose(clip(58), t); SPIN = lambda t: pose(clip(57), t)
if __name__ == '__main__':
    fig, ax = plt.subplots(4, 5, figsize=(17, 12.6)); fig.suptitle('Dual wield combo (concept)', fontsize=19)
    rows = [('Swings 1 and 2', None), ('3rd swing A: Cross Cut (my pick)', (cross, (.10, .28, .41, .46, .55), .16)),
            ('3rd swing B: Double Smash', (SMASH, (.22, .45, .80, .93, 1.02), .16)), ('3rd swing C: Spin (as now)', (SPIN, (.15, .30, .40, .47, .55), .16))]
    a = ax[0]
    panel(a[0], R1, .28, 1, '1: right hand, wind-up'); panel(a[1], R1, .46, 1, '1: right hand, hit', trail=.16)
    panel(a[2], L1, .44, 2, '2: LEFT hand, wind-up (new)'); panel(a[3], L1, .60, 2, '2: LEFT hand, hit (new)', trail=.16)
    panel(a[4], R2, .57, 1, 'today: 2 is the right hand again', trail=.16); a[4].set_facecolor('#5a4a48')
    for r, (name, row) in enumerate(rows):
        ax[r, 0].set_ylabel(name, fontsize=12.5, fontweight='bold')
        if row:
            fn, ts, tr = row
            for c, t in enumerate(ts): panel(ax[r, c], fn, t, 3, ('ready', 'wind-up', 'swing', 'hit', 'follow through')[c], trail=tr if c > 1 else 0)
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(OUT, dpi=75); print(OUT)
