"""Concept render: Dash Step + Flurry Rush, the guard key with two one-handers (or one, nothing in the off hand).
A quick dash in the direction held; started just before an enemy's heavy blow lands, the blow misses and the
hero gets a Flurry Rush: the enemy held in slow motion while every sword press is an instant hit."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/dash_step.png'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle, Circle, Wedge, Arc
RED = (0.80, 0.36, 0.32); SLOW = (0.48, 0.60, 0.80); HERO_BLUE = (0.62, 0.70, 0.86)
EN_YAW = 150


def ground(ax, x0, x1, col='#5b6b45'):
    ax.plot([x0, x1], [0, 0], color=col, lw=1.5, zorder=1)


def panel(ax, title, sub, bg=None):
    ax.set_xlim(-1.4, 5.0); ax.set_ylim(-0.9, 3.1); ax.set_aspect('equal'); ax.axis('off')
    if bg:
        ax.add_patch(Rectangle((-1.4, -0.12), 6.4, 3.22, color=bg, zorder=0))
    ax.set_title(title, fontsize=10, fontweight='bold', color='#222')
    ax.text(1.8, -0.55, sub, ha='center', va='top', fontsize=8, color='#333')
    ground(ax, -1.3, 4.9)


def slash(ax, cx, cy, r, a0, a1, col='#5fb4ff', lw=3, alpha=0.9):
    t = np.radians(np.linspace(a0, a1, 30))
    for w, al in ((lw * 3, 0.15), (lw, 1.0)):
        ax.plot(cx + r * np.cos(t), cy + r * np.sin(t), color=col, lw=w, alpha=al * alpha, solid_capstyle='round', zorder=12)


fig = plt.figure(figsize=(15, 10.6))
fig.suptitle('Dash Step + Flurry Rush - the guard key with two one-handers (or one, nothing in the off hand), any stance',
             fontsize=13, y=0.975)
gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.9], hspace=0.14, wspace=0.04, left=0.02, right=0.98, top=0.92, bottom=0.03)

ax = fig.add_subplot(gs[0, 0])
panel(ax, '1. The enemy winds up a heavy blow', 'its weapon glows red')
draw_hero(ax, full(26, 0.3), xoff=1.3, weapons=DUAL)
draw_hero(ax, full(57, dur(57) * 0.30), xoff=3.6, yaw=EN_YAW, tint=RED, glow='#ff3b2a')

ax = fig.add_subplot(gs[0, 1])
panel(ax, '2. Tap the guard key: DASH STEP', 'a quick 4-yard dash the way you are moving\n(back when no direction is held); here, back')
for k, x in enumerate((1.3, 0.6)):
    draw_hero(ax, full(30, dur(30) * (0.2 + 0.1 * k)), xoff=x, weapons=DUAL, alpha=0.16 + 0.12 * k, z=2 + k)
draw_hero(ax, full(30, dur(30) * 0.35), xoff=-0.3, weapons=DUAL)
for y in (0.8, 1.2, 1.6):
    ax.plot([0.3, 2.0], [y, y], color='#9aa3ad', lw=1.2, alpha=0.7, zorder=2)
draw_hero(ax, full(57, dur(57) * 0.50), xoff=3.7, yaw=EN_YAW, tint=RED, glow='#ff3b2a')
slash(ax, 3.1, 1.0, 1.05, 100, 220, col='#ff3b2a', lw=2.5)
ax.text(2.3, 2.45, 'the blow lands on empty ground', ha='center', fontsize=8, color='#b0261b')

ax = fig.add_subplot(gs[0, 2])
panel(ax, '3. Just in time: FLURRY RUSH', 'the screen goes blue, the enemy is held in slow motion\nand every sword press is an instant hit', bg='#e3ecf8')
draw_hero(ax, full(14, dur(14) * 0.2), xoff=3.8, yaw=EN_YAW, tint=SLOW)
for k, (aid, f, x) in enumerate(((17, 0.22, 0.4), (57, 0.32, 1.05), (17, 0.58, 1.7))):
    draw_hero(ax, full(aid, dur(aid) * f), xoff=x, weapons=DUAL, tint=HERO_BLUE, alpha=0.35 + 0.3 * k, z=3 + 2 * k,
              glow='#5fb4ff')
for cx, cy, r, a0, a1 in ((3.6, 1.5, 0.75, 120, 240), (3.7, 1.3, 0.8, -60, 60), (3.65, 1.8, 0.65, 160, 330)):
    slash(ax, cx, cy, r, a0, a1)
ax.text(3.8, 2.65, 'x8', fontsize=16, fontweight='bold', color='#2a6fc4', ha='center')

# bottom left: the timing
ax = fig.add_subplot(gs[1, 0]); ax.set_xlim(-0.2, 5.2); ax.set_ylim(-1.6, 3.0); ax.axis('off')
ax.set_title('When to dash', fontsize=10, fontweight='bold')
ax.add_patch(Rectangle((0, 1.6), 3.9, 0.45, color='#f3b3a8', zorder=2))
ax.add_patch(Rectangle((2.7, 1.6), 1.2, 0.45, color='#4c9be8', zorder=3))
ax.plot([3.9, 3.9], [1.35, 2.35], color='#b0261b', lw=2.5, zorder=4)
ax.text(1.35, 1.82, 'red wind-up (1.3 s)', ha='center', va='center', fontsize=8)
ax.text(3.3, 2.25, 'perfect\nwindow', ha='center', va='bottom', fontsize=8, color='#1d5fa8')
ax.text(3.9, 1.2, 'the blow\nlands', ha='center', va='top', fontsize=8, color='#b0261b')
ax.annotate('', (3.9, 1.45), (2.7, 1.45), arrowprops=dict(arrowstyle='<->', color='#1d5fa8'))
ax.text(3.3, 1.0, 'last 0.4 s', ha='center', fontsize=8, color='#1d5fa8')
ax.text(2.5, 0.15, 'dash in the blue part: Flurry Rush\n'
        'dash earlier: a normal dodge if you got out of reach\n'
        '(the blow can still catch you)\n'
        'a boss stomp counts the same way', ha='center', va='top', fontsize=8.5, color='#333', linespacing=1.5)

# bottom middle: top-down dash directions
ax = fig.add_subplot(gs[1, 1]); ax.set_xlim(-3.2, 3.2); ax.set_ylim(-3.0, 3.4); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Seen from above (4 yards each way)', fontsize=10, fontweight='bold')
ax.add_patch(Wedge((0, 2.6), 1.9, 225, 315, color='#f3b3a8', alpha=0.8, zorder=1))
ax.add_patch(Circle((0, 2.6), 0.3, color='#c0392b', zorder=3)); ax.text(0.45, 2.75, 'enemy', fontsize=8)
ax.add_patch(Circle((0, 0), 0.3, color='#4a6fa5', zorder=3)); ax.text(0.4, -0.15, 'hero', fontsize=8)
for (dx, dy), lab in (((0, -2.2), 'back (no key held)'), ((-2.2, 0), 'left'), ((2.2, 0), 'right'), ((0, 1.5), 'forward')):
    ax.add_patch(FancyArrowPatch((0, 0), (dx, dy), arrowstyle='-|>', mutation_scale=14, color='#4a6fa5', lw=2, zorder=2))
    ax.text(dx * 1.12, dy * 1.12 - (0.25 if dy < 0 else 0), lab, ha='center', va='center', fontsize=8, color='#333')
ax.text(0, -2.95, 'locked on, left and right circle the enemy', ha='center', fontsize=8, color='#555')

ax = fig.add_subplot(gs[1, 2]); ax.axis('off')
txt = ("Proposed numbers (for you to change)\n"
       " - Dash Step: no rage, 1.2 sec cooldown, 4 yards in\n"
       "   0.2 sec; a quick tap of the guard key\n"
       " - Flurry Rush: 3 sec; the enemy is stunned and\n"
       "   shown in slow motion, the screen tints blue\n"
       " - in it every sword press hits at once (left, right,\n"
       "   left...), no swing lock: about 8 hits if you mash;\n"
       "   each is a normal swing and can crit\n"
       " - once per heavy blow; the enemy's next heavy\n"
       "   blow comes on its normal timer afterwards\n\n"
       "The animations: the hero's own dodge for the dash,\n"
       "his one-handed swings sped up for the flurry; the\n"
       "slow motion is the one you liked on the wind-ups.")
ax.text(0.0, 0.97, txt, va='top', ha='left', fontsize=9.1, color='#222', linespacing=1.45,
        bbox=dict(boxstyle='round,pad=0.8', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=90)
print(OUT)
