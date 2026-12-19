"""Concept render: enemy guard. Normal enemies guard once, at low health (step back, 4 s, bubble); elites and
bosses answer a charged attack with a 2-s counter guard (no step back, unbreakable, counters a charged attack
that lands into it). Creature bodies use their CombatWound flinch frozen at its brace (dumps in /tmp/crx)."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/enemy_guard.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'heavy_blow_bodies'))
from hero import *
import m2pose
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch, Ellipse
PLAIN = (0.66, 0.6, 0.55); GOLD = (0.78, 0.62, 0.35); RED = (0.80, 0.36, 0.32); EN_YAW = 150
LL = np.array([0.4, -0.7, 0.6]); LL /= np.linalg.norm(LL)


def bubble(ax, x, w=1.9, h=2.5, col='#8fd3ff', y0=-0.1):
    ax.add_patch(Ellipse((x, y0 + h / 2), w, h, fc=col, alpha=0.16, ec=col, lw=2.2, zorder=15))


def counter_rim(ax, x, w=1.9, h=2.5):
    for lw, al in ((10, 0.12), (5, 0.3), (2, 0.95)):
        ax.add_patch(Ellipse((x, h / 2 - 0.1), w, h, fill=False, ec='#ff9a1f', lw=lw, alpha=al, zorder=15))


def stars(ax, x, y):
    for a in np.linspace(0, 2 * np.pi, 6)[:-1]:
        px, py = x + 0.45 * np.cos(a), y + 0.14 * np.sin(a)
        t = np.linspace(0, 2 * np.pi, 11)[:-1]; r = np.where(np.arange(10) % 2, 0.04, 0.1)
        ax.add_patch(Polygon(np.c_[px + r * np.cos(t), py + r * np.sin(t)], color='#f2c230', zorder=22))


def panel(ax, title, sub, xl=(-1.4, 5.0)):
    ax.set_xlim(*xl); ax.set_ylim(-1.0, 3.3); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.text(sum(xl) / 2, -0.5, sub, ha='center', va='top', fontsize=8)
    ax.plot([xl[0] + 0.1, xl[1] - 0.1], [0, 0], color='#5b6b45', lw=1.5)


def creature(ax, name, aid, frac, label):
    m = m2pose.load(f'/tmp/crx/{name}.txt'); P = m2pose.skin(m, m2pose.pose(m, m2pose.seq(m, aid), frac))
    a = np.radians(-30); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); P = P @ R.T
    P[:, 0] -= P[:, 0].mean(); P[:, 2] -= P[:, 2].min(); s = 1.0 / max(P[:, 2].max(), np.ptp(P[:, 0]) / 1.5); P *= s * 1.9
    F = m['F']; tri = F[np.argsort(P[F][:, :, 1].mean(1))[::-1]]
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.3 + 0.65 * np.abs(n @ LL)
    ax.add_collection(PolyCollection(np.stack([P[tri][:, :, 0], P[tri][:, :, 2]], -1),
                                     facecolors=np.c_[sh * .62, sh * .6, sh * .58], edgecolors='none', zorder=5))
    bubble(ax, 0, w=max(2.2, np.ptp(P[:, 0]) + 0.5), h=P[:, 2].max() + 0.6)
    ax.set_xlim(-1.8, 1.8); ax.set_ylim(-0.6, 2.8); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(label, fontsize=8)
    ax.plot([-1.7, 1.7], [0, 0], color='#5b6b45', lw=1.2)


fig = plt.figure(figsize=(17, 13.5))
fig.suptitle('Enemy guard', fontsize=14, y=0.995)
outer = fig.add_gridspec(3, 1, height_ratios=[1, 0.75, 1.05], hspace=0.22, left=0.02, right=0.98, top=0.935, bottom=0.02)
fig.text(0.02, 0.968, 'NORMAL ENEMIES: once per fight, at low health - step back, then guard for 4 sec',
         fontsize=11, fontweight='bold', color='#1d5fa8')
g1 = outer[0].subgridspec(1, 3, wspace=0.05)
ax = fig.add_subplot(g1[0]); panel(ax, '1. Low health: it steps back', 'about 2 yards away from the hero first')
draw_hero(ax, hybrid(27, 0.3, 27, 0.3), xoff=0.0)
draw_hero(ax, full(26, 0.3), xoff=2.6, yaw=EN_YAW, tint=PLAIN, alpha=0.25, weapons=DUAL[:1])
draw_hero(ax, full(13, dur(13) * 0.4), xoff=4.0, yaw=EN_YAW, tint=PLAIN, weapons=DUAL[:1])
ax.add_patch(FancyArrowPatch((2.7, 0.3), (3.9, 0.3), arrowstyle='-|>', mutation_scale=14, color='#666'))
ax.text(4.0, 2.55, '30% health', ha='center', fontsize=8, color='#a33')
ax = fig.add_subplot(g1[1]); panel(ax, '2. GUARD (4 sec): it holds still', 'it does not move or turn to face you; '
                                     'hits from the front: Blocked')
draw_hero(ax, hybrid(27, 0.3, 27, 0.3), xoff=0.2)
draw_hero(ax, full(21, dur(21) * 0.35), xoff=3.4, yaw=EN_YAW, tint=PLAIN, weapons=DUAL[:1])
bubble(ax, 3.35)
for y, t in ((2.3, 'Blocked'), (1.75, 'Blocked')):
    ax.text(2.0, y, t, fontsize=9, color='#777', fontweight='bold')
ax = fig.add_subplot(g1[2]); ax.axis('off')
ax.text(0.0, 0.98, "Gets through a normal enemy's guard (and breaks it):\n"
        "  - Guard Crush (the charge)\n  - Dash Step and its Flurry Rush\n  - Earthbreaker\n"
        "  - the Shield Slam charge attack\n  - the plunge\n  - anything that hits it from behind\n\n"
        "Blocked: every other hit, arrows and the boomerang from\nthe front, and every effect - stuns, slows, roots, silences.\n"
        "Bleeds and other damage over time put on BEFORE the guard\nkeep ticking.",
        va='top', fontsize=9.5, linespacing=1.45, bbox=dict(boxstyle='round,pad=0.7', fc='#f6f4ef', ec='#c9c2b3'))

fig.text(0.02, 0.615, 'Other bodies: their flinch held at the brace, the same pale guard bubble', fontsize=10,
         fontweight='bold', color='#1d5fa8')
g2 = outer[1].subgridspec(1, 6, wspace=0.05)
for k, (name, f, lab) in enumerate((('Bear', 0.25, 'bear: hunched'), ('Wolf', 0.25, 'wolf, cat: crouched'),
                                    ('Raptor', 0.2, 'raptor: reared back'), ('MountainGiant', 0.3, 'giant, golem: braced'),
                                    ('DragonOnyxia', 0.3, 'dragonkin: pulled in'), ('Scorpion', 0.35, 'scorpion, spider: tucked'))):
    creature(fig.add_subplot(g2[k]), name, 9, f, lab)

fig.text(0.02, 0.37, "ELITES AND BOSSES: the 2-sec counter guard - when you start charging a charged attack",
         fontsize=11, fontweight='bold', color='#b8650f')
g3 = outer[2].subgridspec(1, 4, wspace=0.05, width_ratios=[1, 1, 1, 1.05])
ax = fig.add_subplot(g3[0]); panel(ax, '1. You start charging', 'it guards at once, no step back;\nan orange counter rim')
draw_hero(ax, hybrid(27, 0.3, 18, dur(18) * 0.31), xoff=0.2)
ax.add_patch(Rectangle((-0.6, 2.55), 1.6, 0.22, fc='#333', zorder=20)); ax.add_patch(Rectangle((-0.6, 2.55), 0.6, 0.22, fc='#ffb52e', zorder=21))
draw_hero(ax, full(22, dur(22) * 0.4), xoff=3.4, yaw=EN_YAW, tint=GOLD)
counter_rim(ax, 3.35)
ax.text(3.4, 2.65, 'COUNTER GUARD 2 s', ha='center', fontsize=8, color='#b8650f', fontweight='bold')
ax = fig.add_subplot(g3[1]); panel(ax, '2a. Released into the guard', 'it catches the blow and hits back: you are\n'
                                   'stunned and take its best attack')
draw_hero(ax, full(14, dur(14) * 0.3), xoff=0.9, tint=(0.62, 0.62, 0.66)); stars(ax, 0.85, 2.3)
draw_hero(ax, full(57, dur(57) * 0.5), xoff=3.2, yaw=EN_YAW, tint=RED, glow='#ff3b2a')
ax.text(2.2, 2.65, 'COUNTER!', ha='center', fontsize=11, color='#c0392b', fontweight='bold')
ax = fig.add_subplot(g3[2]); panel(ax, '2b. Keep holding past the 2 sec', 'the guard drops - now let go:\nthe charged attack lands')
draw_hero(ax, full(18, dur(18) * 0.62), xoff=1.4)
draw_hero(ax, full(9, dur(9) * 0.3), xoff=3.6, yaw=EN_YAW, tint=GOLD)
ax.text(3.6, 2.65, 'guard down', ha='center', fontsize=8, color='#555')
ax = fig.add_subplot(g3[3]); ax.axis('off')
ax.text(0.0, 0.98, "Proposed rules (for you to change)\n"
        " - starts the moment a charge bar starts (Spin Attack, Earthbreaker,\n   Shield Slam, Charged Shot) within 10 yards of it\n"
        " - 2 sec, then a 2-sec cooldown before it can guard again\n"
        " - can't be broken by anything; blocks every hit and effect\n"
        " - a charged attack landing in it: the counter - a 2-sec stun on\n   you + the damage of its heavy blow (casters: their shadow ball)\n"
        " - other hits into it are just Blocked (no counter)\n"
        " - Earthbreaker's 3-sec charge outlasts it: hold, then hit\n"
        " - elites and bosses no longer use the 4-sec guard",
        va='top', fontsize=9.3, linespacing=1.45, bbox=dict(boxstyle='round,pad=0.7', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=80)
print(OUT)
