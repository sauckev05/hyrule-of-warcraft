"""Concept render: step 5, stagger. Every hit the hero lands fills an enemy's hidden stagger; it shows on the
enemy (bigger flinches as it fills), and when it breaks the enemy drops (CombatCritical's reel, then Death held
part-way: down on its knees / belly) for a few seconds, taking extra damage. Creature bodies from the /tmp/crx
dumps; the humanoid is the hero mannequin (key2_render/hero.py)."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/stagger.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render')); sys.path.insert(0, os.path.join(HERE, '..', 'heavy_blow_bodies'))
from hero import *
import m2pose
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Ellipse
PLAIN = (0.66, 0.6, 0.55); DAZED = (0.62, 0.60, 0.72); EN_YAW = 150
LL = np.array([0.4, -0.7, 0.6]); LL /= np.linalg.norm(LL)


def stars(ax, x, y, r=0.45):
    for a in np.linspace(0, 2 * np.pi, 6)[:-1]:
        px, py = x + r * np.cos(a), y + 0.3 * r * np.sin(a)
        t = np.linspace(0, 2 * np.pi, 11)[:-1]; rr = np.where(np.arange(10) % 2, 0.04, 0.1)
        ax.add_patch(Polygon(np.c_[px + rr * np.cos(t), py + rr * np.sin(t)], color='#f2c230', zorder=22))
    ax.add_patch(Ellipse((x, y), 2 * r, 0.6 * r, fill=False, ec='#f2c230', lw=1, ls='--', zorder=21))


def spark(ax, x, y, r=0.3):
    a = np.linspace(0, 2 * np.pi, 13)[:-1]; rr = np.where(np.arange(12) % 2, r * 0.4, r)
    ax.add_patch(Polygon(np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], color='#ffe28a', zorder=20))


def creature(ax, name, aid, frac, tint=PLAIN, xoff=0.0, h=1.9):
    m = m2pose.load(f'/tmp/crx/{name}.txt'); P = m2pose.skin(m, m2pose.pose(m, m2pose.seq(m, aid), frac))
    a = np.radians(-30); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); P = P @ R.T
    m0 = m2pose.skin(m, m2pose.pose(m, m2pose.seq(m, 0), 0.0)) @ R.T     # scale by the standing body
    s = min(h / (m0[:, 2].max() - m0[:, 2].min()), 2.5 / np.ptp(m0[:, 0]))
    P[:, 0] -= m0[:, 0].mean(); P[:, 2] -= m0[:, 2].min(); P *= s; P[:, 0] += xoff
    F = m['F']; tri = F[np.argsort(P[F][:, :, 1].mean(1))[::-1]]
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.3 + 0.65 * np.abs(n @ LL)
    ax.add_collection(PolyCollection(np.stack([P[tri][:, :, 0], P[tri][:, :, 2]], -1),
                                     facecolors=np.clip(sh[:, None] * np.array(tint), 0, 1), edgecolors='none', zorder=5))
    return P[:, 2].max()


fig = plt.figure(figsize=(17, 12.5))
fig.suptitle('Step 5: stagger - every hit fills it, the enemy shows it, and when it breaks the enemy goes down',
             fontsize=14, y=0.99)
outer = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.25, 0.62], hspace=0.2, left=0.02, right=0.98, top=0.955, bottom=0.02)

# row 1: the story on a humanoid
g1 = outer[0].subgridspec(1, 4, wspace=0.03)
steps = [('1. Hits fill it', 'an ordinary flinch per hit (as now)', full(9, dur(9) * 0.25), None, 0.2),
         ('2. Past half: it reels', 'each hit throws it back harder', full(10, dur(10) * 0.3), None, 0.6),
         ('3. Full: STAGGERED', 'down on a knee for 3 sec: its wind-up\nbroken, +50% damage taken, dazed',
          full(141, 0.2), 'stars', 1.0),
         ('4. Back up', 'the meter starts again from empty;\n5 sec before it can fill again', full(26, 0.3), None, 0.0)]
for k, (title, sub, G, extra, fill) in enumerate(steps):
    ax = fig.add_subplot(g1[k]); ax.set_xlim(-1.6, 3.4); ax.set_ylim(-1.1, 3.2); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, fontsize=10.5, fontweight='bold'); ax.plot([-1.5, 3.3], [0, 0], color='#5b6b45', lw=1.5)
    draw_hero(ax, G, xoff=1.6, yaw=EN_YAW, tint=DAZED if extra else PLAIN, weapons=DUAL[:1])
    if k in (0, 1):
        draw_hero(ax, full(17, dur(17) * 0.55), xoff=-0.2, weapons=DUAL[:1], alpha=0.55)
        spark(ax, 0.95, 1.45, 0.22 + 0.1 * k)
    if extra:
        stars(ax, 1.6, 1.75 if k == 2 else 2.3)
        ax.text(1.6, 2.6, 'STAGGERED!', ha='center', fontsize=10, color='#b8650f', fontweight='bold')
    ax.text(0.9, -0.5, sub, ha='center', va='top', fontsize=8.5)
    # only for the reader: how full (the game shows no bar)
    ax.add_patch(Rectangle((-1.2, 2.85), 1.4, 0.14, fc='none', ec='#bbb', lw=0.8, ls='--'))
    ax.add_patch(Rectangle((-1.2, 2.85), 1.4 * fill, 0.14, fc='#e9b44c', ec='none', alpha=0.6))
fig.text(0.02, 0.672, '(the dashed meter is only for this sheet - in game there is no bar, the enemy shows it)', fontsize=8.5,
         color='#777')

# row 2: per body - reel and down
fig.text(0.02, 0.652, 'Every body: its big flinch (CombatCritical) for the reel, its death fall held part-way for the stagger',
         fontsize=10.5, fontweight='bold', color='#1d5fa8')
g2 = outer[1].subgridspec(2, 9, wspace=0.02, hspace=0.12)
bodies = [('human', None, 0.3, 0.2), ('Bear', 'Bear', 0.3, 0.3), ('Wolf', 'Wolf', 0.3, 0.3), ('Raptor', 'Raptor', 0.3, 0.3),
          ('giant', 'MountainGiant', 0.3, 0.3), ('golem', 'GolemStone', 0.3, 0.45), ('dragon', 'DragonOnyxia', 0.3, 0.3),
          ('scorpion', 'Scorpion', 0.3, 0.3), ('spider', 'Tarantula', 0.3, 0.3)]
for c, (label, name, reel, down) in enumerate(bodies):
    for r in range(2):
        ax = fig.add_subplot(g2[r, c]); ax.set_xlim(-1.5, 1.5); ax.set_ylim(-0.3, 2.6); ax.set_aspect('equal'); ax.axis('off')
        ax.plot([-1.4, 1.4], [0, 0], color='#5b6b45', lw=1)
        if name is None:
            draw_hero(ax, full(10, dur(10) * reel) if r == 0 else full(141, down), xoff=0.0, yaw=EN_YAW,
                      tint=PLAIN if r == 0 else DAZED, weapons=DUAL[:1])
            top = 1.9 if r == 0 else 1.3
        else:
            top = creature(ax, name, 10 if r == 0 else 1, reel if r == 0 else down, PLAIN if r == 0 else DAZED)
        if r == 1:
            stars(ax, 0.0, min(top, 2.2) + 0.15, 0.35)
        ax.set_title(f'{label}: {"reel" if r == 0 else "staggered"}', fontsize=8)

# row 3: numbers
g3 = outer[2].subgridspec(1, 2, wspace=0.04)
ax = fig.add_subplot(g3[0]); ax.axis('off')
ax.text(0.0, 0.98, "How much each hit fills (proposed; the meter: normal 100, elite 200, boss 400)\n"
        "  - a sword swing: one-hander 8, each dual-wield hand 5, two-hander 15; the combo's 3rd slash x1.5\n"
        "  - Spin Attack 20 a strike, Earthbreaker 60, Shield Slam charge attack 50\n"
        "  - Guard Crush 40, jump attack 30, plunge 40\n"
        "  - a shield block of a heavy blow 50 (the block's own short stagger stays)\n"
        "  - Flurry Rush 6 a press; an arrow 5, a Charged Shot 25, the boomerang 5\n"
        "  - 5 sec after the last hit it drains away over about 5 sec",
        va='top', fontsize=9.6, linespacing=1.5, bbox=dict(boxstyle='round,pad=0.7', fc='#f6f4ef', ec='#c9c2b3'))
ax = fig.add_subplot(g3[1]); ax.axis('off')
ax.text(0.0, 0.98, "When it breaks (proposed)\n"
        "  - down for 3 sec (bosses 2 sec), dazed stars over it, a 'Staggered!' notice\n"
        "  - any wind-up or cast is broken; it takes +50% damage while down\n"
        "  - then it gets up and can't be staggered again for 5 sec\n"
        "  - the short staggers that exist today (guard broken, shield block, Flurry hold) use the\n"
        "    reel pose instead of the stun sway\n"
        "  - later (checklist): the finishing blow - a plunge or jump attack on a staggered enemy",
        va='top', fontsize=9.6, linespacing=1.5, bbox=dict(boxstyle='round,pad=0.7', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=78)
print(OUT)
