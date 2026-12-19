"""Concept render v2: Guard Crush as a straight Intercept-style charge (20 yards, no target needed): the hero's
body is the hit box, every enemy in the way gets the Guard Crush hit; wind-ups and normal enemies' guards break."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/crush_charge.png'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch, Ellipse
RED = (0.80, 0.36, 0.32); PLAIN = (0.66, 0.6, 0.55); DAZED = (0.55, 0.58, 0.70); EN_YAW = 150


def burst(ax, x, y, r=0.6, col='#ffd23a'):
    a = np.linspace(0, 2 * np.pi, 17)[:-1]; rr = np.where(np.arange(16) % 2, r * 0.45, r)
    ax.add_patch(Polygon(np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], color=col, zorder=20, alpha=0.95))
    ax.add_patch(Polygon(np.c_[x + rr * 0.55 * np.cos(a), y + rr * 0.55 * np.sin(a)], color='white', zorder=21))


def streaks(ax, x0, x1, col, ys=(0.5, 0.85, 1.2, 1.55, 1.9), lw=2.2):
    for k, y in enumerate(ys):
        xs = x0 + (k % 2) * 0.6
        for w, al in ((lw * 3.5, 0.12), (lw, 0.85)):
            ax.plot([xs, x1], [y, y], color=col, lw=w, alpha=al, solid_capstyle='round', zorder=2)


def bubble(ax, x, h=2.3, col='#8fd3ff'):
    ax.add_patch(Ellipse((x, h / 2), 1.9, h + 0.4, fill=True, fc=col, alpha=0.18, ec=col, lw=2, zorder=15))


def stars(ax, x, y):
    for a in np.linspace(0, 2 * np.pi, 6)[:-1]:
        px, py = x + 0.45 * np.cos(a), y + 0.14 * np.sin(a)
        t = np.linspace(0, 2 * np.pi, 11)[:-1]; r = np.where(np.arange(10) % 2, 0.04, 0.1)
        ax.add_patch(Polygon(np.c_[px + r * np.cos(t), py + r * np.sin(t)], color='#f2c230', zorder=22))


fig = plt.figure(figsize=(16, 10.5))
fig.suptitle('Guard Crush v2 - a straight 20-yard charge (Intercept\'s run, trail and sound), two-hander, the guard key',
             fontsize=13, y=0.975)
gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.95], width_ratios=[1.25, 1], hspace=0.15, wspace=0.05,
                      left=0.02, right=0.98, top=0.92, bottom=0.03)

ax = fig.add_subplot(gs[0, :]); ax.set_xlim(-2, 24); ax.set_ylim(-1.6, 3.4); ax.set_aspect('equal'); ax.axis('off')
ax.plot([-2, 24], [0, 0], color='#5b6b45', lw=1.5)
for x in range(0, 21, 5):
    ax.plot([x, x], [-0.15, 0.0], color='#5b6b45'); ax.text(x, -0.45, f'{x} yd', ha='center', fontsize=8, color='#555')
for k, x in enumerate((0.0, 3.5, 8.0, 12.5)):
    draw_hero(ax, full(5, dur(5) * (0.15 + 0.25 * (k % 2))), xoff=x, alpha=0.14 + 0.06 * k, z=3)
streaks(ax, 0.3, 19.0, '#e8402a')
draw_hero(ax, full(5, dur(5) * 0.4), xoff=19.6)
# enemies on the way
draw_hero(ax, full(14, dur(14) * 0.2), xoff=5.5, yaw=EN_YAW, tint=PLAIN); burst(ax, 5.2, 1.4)
ax.text(5.5, 2.7, 'in the way: hit', ha='center', fontsize=9)
draw_hero(ax, full(14, dur(14) * 0.3), xoff=10.5, yaw=EN_YAW, tint=DAZED); burst(ax, 10.2, 1.4); stars(ax, 10.5, 2.25)
ax.text(10.5, 2.75, 'was winding up a heavy blow:\nGUARD BROKEN, 2 s stagger', ha='center', fontsize=9, color='#1d5fa8')
draw_hero(ax, full(14, dur(14) * 0.3), xoff=15.5, yaw=EN_YAW, tint=DAZED); burst(ax, 15.2, 1.4); stars(ax, 15.5, 2.25)
ax.text(15.5, 2.75, 'a normal enemy on guard:\nguard broken too', ha='center', fontsize=9, color='#1d5fa8')
ax.text(19.6, 2.6, 'stops at 20 yd\n(or at a wall / ledge)', ha='center', fontsize=9)
ax.text(1.0, -1.2, 'red trail = Intercept\'s own; the hero runs it with Intercept\'s animation and sound', fontsize=9, color='#a33')

# top-down corridor
ax = fig.add_subplot(gs[1, 0]); ax.set_xlim(-2, 24); ax.set_ylim(-5, 5); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Seen from above: the body is the hit box', fontsize=10, fontweight='bold')
ax.add_patch(Rectangle((0, -1.0), 20, 2.0, color='#f4c5b8', alpha=0.7, zorder=1))
ax.add_patch(FancyArrowPatch((0, 0), (20, 0), arrowstyle='-|>', mutation_scale=18, color='#c0392b', lw=2, zorder=3))
ax.add_patch(Circle((0, 0), 0.5, color='#4a6fa5', zorder=4)); ax.text(0, -1.7, 'hero', ha='center', fontsize=8)
for x, y, hit in ((5.5, 0.4, True), (10.5, -0.5, True), (15.5, 0.2, True), (8, 2.6, False), (13, -3.0, False)):
    ax.add_patch(Circle((x, y), 0.55, color='#c0392b' if hit else '#999', zorder=4))
    ax.text(x, y + (0.9 if y >= 0 else -1.1), 'hit' if hit else 'missed', ha='center', fontsize=8, color='#333')
ax.text(10, 1.3, 'about 2 yards wide', ha='center', fontsize=8, color='#7a2a1a')
ax.text(10, -4.6, 'no target needed: it goes the way the hero faces (locked on: at the locked enemy and on past it)',
        ha='center', fontsize=8.5, color='#444')

ax = fig.add_subplot(gs[1, 1]); ax.axis('off')
txt = ("Proposed numbers (for you to change)\n"
       " - 15 rage, 6 sec cooldown, the guard key with a two-hander\n"
       " - 20 yards at Intercept's speed (about 0.8 sec)\n"
       " - every enemy the hero runs through: one weapon swing with\n"
       "   the same hit effect as now (the spark and clang), once each\n"
       " - one winding up a heavy blow or a shadow ball: the wind-up is\n"
       "   broken, 2 sec stagger; a normal enemy on guard: guard broken\n"
       " - an elite's or boss's 2-sec counter guard can't be broken:\n"
       "   the charge goes through it with no damage (and no counter,\n"
       "   since it isn't a charged attack)\n"
       " - stops early at a wall, a big drop, or deep water\n"
       " - the old lunge and its shove are gone")
ax.text(0.0, 0.97, txt, va='top', ha='left', fontsize=9.6, color='#222', linespacing=1.5,
        bbox=dict(boxstyle='round,pad=0.8', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=85)
print(OUT)
