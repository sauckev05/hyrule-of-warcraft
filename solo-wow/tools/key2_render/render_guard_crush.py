"""Concept render: Guard Crush, the guard key with a two-hander (no shield). The hero lunges and rams the flat of
the two-hander, braced crosswise (Parry2H arms on the ShieldBash lunge legs), into the enemy. Into a heavy-blow
wind-up it breaks the blow and staggers the enemy; otherwise it is a shove."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/guard_crush.png'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Ellipse
rng = np.random.default_rng(5)
RED = (0.80, 0.36, 0.32); DAZED = (0.55, 0.58, 0.70)
EN_YAW = 150


def brace(f):          # standing, the two-hander coming crosswise
    return hybrid(27, 0.3, 22, dur(22) * f)


def lunge(f):          # the lunge: ShieldBash legs, Parry2H arms
    return hybrid(59, dur(59) * f, 22, dur(22) * 0.40)


def ground(ax, x0, x1):
    ax.plot([x0, x1], [0, 0], color='#5b6b45', lw=1.5, zorder=1)


def burst(ax, x, y, r=0.55, col='#ffd23a'):
    a = np.linspace(0, 2 * np.pi, 17)[:-1]; rr = np.where(np.arange(16) % 2, r * 0.45, r)
    ax.add_patch(Polygon(np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], color=col, zorder=9, alpha=0.95))
    ax.add_patch(Polygon(np.c_[x + rr * 0.55 * np.cos(a), y + rr * 0.55 * np.sin(a)], color='white', zorder=10))


def speed(ax, x0, x1, ys):
    for y in ys:
        ax.plot([x0, x1], [y, y], color='#9aa3ad', lw=1.2, alpha=0.7, zorder=2)


def stars(ax, x, y):
    for k, a in enumerate(np.linspace(0, 2 * np.pi, 6)[:-1]):
        px, py = x + 0.45 * np.cos(a), y + 0.14 * np.sin(a)
        t = np.linspace(0, 2 * np.pi, 11)[:-1]; r = np.where(np.arange(10) % 2, 0.04, 0.1)
        ax.add_patch(Polygon(np.c_[px + r * np.cos(t), py + r * np.sin(t)], color='#f2c230', zorder=11))
    ax.add_patch(Ellipse((x, y), 0.95, 0.3, fill=False, ec='#f2c230', lw=1, ls='--', zorder=10))


def panel(ax, title, sub):
    ax.set_xlim(-1.4, 5.0); ax.set_ylim(-0.9, 3.1); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, fontsize=10, fontweight='bold', color='#222')
    ax.text(1.8, -0.55, sub, ha='center', va='top', fontsize=8, color='#333', wrap=True)
    ground(ax, -1.3, 4.9)


fig = plt.figure(figsize=(15, 10.2))
fig.suptitle('Guard Crush - the guard key with a two-hander (no shield), any stance', fontsize=13, y=0.975)
gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.82], hspace=0.12, wspace=0.04, left=0.02, right=0.98, top=0.92, bottom=0.03)

ax = fig.add_subplot(gs[0, 0])
panel(ax, '1. The enemy winds up a heavy blow', 'its weapon glows red: the same telling you\nalready dodge, roll or block')
draw_hero(ax, brace(0.25), xoff=0.0)
draw_hero(ax, full(57, dur(57) * 0.30), xoff=3.6, yaw=EN_YAW, tint=RED, glow='#ff3b2a')
ax.text(3.6, 2.75, 'heavy blow coming', ha='center', fontsize=8, color='#b0261b')

ax = fig.add_subplot(gs[0, 1])
panel(ax, '2. Tap the guard key: GUARD CRUSH', 'he lunges 3 yards and rams the flat of the two-hander,\nbraced crosswise in both hands, into the enemy')
for k, f in enumerate((0.10, 0.15)):
    draw_hero(ax, lunge(f), xoff=-0.9 + 0.9 * k, alpha=0.18 + 0.12 * k, z=2 + k)
speed(ax, -1.2, 1.2, (0.9, 1.3, 1.7))
draw_hero(ax, lunge(0.21), xoff=1.55)
draw_hero(ax, full(57, dur(57) * 0.30), xoff=3.6, yaw=EN_YAW, tint=RED, glow='#ff3b2a')
burst(ax, 2.75, 1.55)

ax = fig.add_subplot(gs[0, 2])
panel(ax, '3. GUARD BROKEN', 'the heavy blow is cancelled and the enemy reels for\n2 seconds (stagger): free hits, or an Earthbreaker')
draw_hero(ax, hybrid(27, 0.3, 27, 0.3), xoff=1.2)
draw_hero(ax, full(14, dur(14) * 0.3), xoff=3.9, yaw=EN_YAW, tint=DAZED)
stars(ax, 3.85, 2.25)
ax.add_patch(FancyArrowPatch((3.0, 0.25), (3.75, 0.25), arrowstyle='-|>', mutation_scale=12, color='#666', zorder=6))
ax.text(3.35, -0.25, 'pushed back', fontsize=7, color='#555', ha='center')

# bottom row: the shove, the numbers, who gets it
ax = fig.add_subplot(gs[1, 0])
panel(ax, 'No wind-up: a shove', 'normal weapon damage and a 2-yard knockback -\nroom to breathe, or to start a charge')
draw_hero(ax, lunge(0.21), xoff=0.9)
draw_hero(ax, full(16, dur(16) * 0.15), xoff=3.4, yaw=EN_YAW, tint=(0.66, 0.6, 0.55), alpha=0.25)
draw_hero(ax, full(14, dur(14) * 0.2), xoff=4.1, yaw=EN_YAW, tint=(0.66, 0.6, 0.55))
burst(ax, 2.05, 1.55, r=0.35, col='#ffe28a')
ax.add_patch(FancyArrowPatch((3.3, 0.25), (4.3, 0.25), arrowstyle='-|>', mutation_scale=12, color='#666', zorder=6))

ax = fig.add_subplot(gs[1, 1:]); ax.axis('off')
txt = ("Proposed numbers (for you to change)\n"
       "  - 15 rage, 6 sec cooldown; a quick tap of the guard key, works on the move and locked on\n"
       "  - lunge 3 yards toward the locked enemy (straight ahead when not locked)\n"
       "  - hit = one normal weapon swing; it can crit\n"
       "  - into a heavy-blow wind-up (red glow) or a boss stomp: the blow is cancelled, 2 sec stagger, then the\n"
       "    enemy's next heavy blow comes on its normal timer (bosses 4.5-6.5 s)\n"
       "  - too early or too late (no red glow yet / the blow already landed): just the shove\n\n"
       "Who gets which guard-key move (decided by what you hold, in any stance)\n"
       "  - shield: the shield block, unchanged\n"
       "  - two-hander: Guard Crush (this sheet)\n"
       "  - two one-handers (or one with nothing in the off hand): Dash Step + Flurry Rush (the other sheet)\n\n"
       "The animation: the hero's own lunge (Shield Bash legs) with the two-handed block arms, so no new model work;\n"
       "the enemy's reel uses its stun animation until step 5 (stagger) gives it a proper one.")
ax.text(0.02, 0.97, txt, va='top', ha='left', fontsize=9.3, family='DejaVu Sans', color='#222', linespacing=1.45,
        bbox=dict(boxstyle='round,pad=0.8', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=90)
print(OUT)
