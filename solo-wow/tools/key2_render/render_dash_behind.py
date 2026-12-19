"""Concept render v2: Dash Step only when an enemy telegraphs (heavy-blow or shadow-ball wind-up, or a normal
enemy's guard): an Intercept-style dash with a blue trail in an arc around to the enemy's back, then the Flurry
Rush with Sweeping Strikes' swirl around the hero."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jr/dash_behind.png'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch, Ellipse, Wedge, Arc
RED = (0.80, 0.36, 0.32); SLOW = (0.48, 0.60, 0.80); HERO_BLUE = (0.62, 0.70, 0.86)

fig = plt.figure(figsize=(16, 11))
fig.suptitle('Dash Step v2 - only when an enemy telegraphs: a blue Intercept dash around to its back, then the Flurry Rush',
             fontsize=13, y=0.975)
gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.95], hspace=0.14, wspace=0.05, left=0.02, right=0.98, top=0.92, bottom=0.03)

# 1: when it can be used
ax = fig.add_subplot(gs[0, 0]); ax.set_xlim(-1.4, 5.0); ax.set_ylim(-0.9, 3.4); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('1. An enemy telegraphs: DASH STEP lights up', fontsize=10, fontweight='bold')
ax.plot([-1.3, 4.9], [0, 0], color='#5b6b45', lw=1.5)
draw_hero(ax, full(26, 0.3), xoff=0.4, weapons=DUAL)
draw_hero(ax, full(57, dur(57) * 0.30), xoff=3.6, yaw=150, tint=RED, glow='#ff3b2a')
ax.add_patch(Rectangle((-0.3, 2.75), 1.9, 0.45, color='#1d5fa8', alpha=0.9, zorder=20))
ax.text(0.65, 2.97, 'DASH STEP  [2]', ha='center', va='center', fontsize=9, color='white', fontweight='bold', zorder=21)
ax.text(1.8, -0.55, 'a heavy-blow or shadow-ball wind-up (red glow), or a normal\nenemy on guard, within 10 yards; '
        'any other time key 2 does nothing', ha='center', va='top', fontsize=8)

# 2: top-down arc
ax = fig.add_subplot(gs[0, 1]); ax.set_xlim(-4, 4); ax.set_ylim(-4.4, 5.0); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('2. Tap key 2: the dash goes around to its back', fontsize=10, fontweight='bold')
ax.add_patch(Wedge((0, 2.2), 2.2, 225, 315, color='#f3b3a8', alpha=0.8, zorder=1))
ax.add_patch(Circle((0, 2.2), 0.45, color='#c0392b', zorder=4)); ax.text(0.6, 2.4, 'enemy\n(facing you)', fontsize=8)
ax.add_patch(Circle((0, -2.5), 0.4, color='#4a6fa5', alpha=0.35, zorder=4)); ax.text(0.55, -2.6, 'start', fontsize=8)
u = np.linspace(0, 1, 80)[:, None]                  # a cubic curve from the start around the enemy's side
P0, P1, P2, P3 = (np.array(v) for v in ((0, -2.5), (-3.4, -1.2), (-3.2, 4.8), (0, 3.9)))
C = (1 - u) ** 3 * P0 + 3 * (1 - u) ** 2 * u * P1 + 3 * (1 - u) * u ** 2 * P2 + u ** 3 * P3
px, py = C[:, 0], C[:, 1]
for w, al in ((14, 0.12), (8, 0.25), (3, 0.95)):
    ax.plot(px, py, color='#4fa8ff', lw=w, alpha=al, solid_capstyle='round', zorder=3)
ax.add_patch(FancyArrowPatch((px[-6], py[-6]), (px[-1], py[-1]), arrowstyle='-|>', mutation_scale=18, color='#1d5fa8', zorder=5))
ax.add_patch(Circle((px[-1], py[-1]), 0.4, color='#4a6fa5', zorder=6)); ax.text(px[-1] + 0.55, py[-1] - 0.1, 'hero, behind it', fontsize=8)
ax.text(0, -3.6, 'blue trail (Intercept\'s, recoloured by the Zelda client), Intercept\'s sound;\n'
        'it lands about 1.5 yards behind the enemy, facing its back', ha='center', fontsize=8)

# 3: flurry with sweeping swirl
ax = fig.add_subplot(gs[0, 2]); ax.set_xlim(-1.4, 5.0); ax.set_ylim(-0.9, 3.4); ax.set_aspect('equal'); ax.axis('off')
ax.add_patch(Rectangle((-1.4, -0.12), 6.4, 3.5, color='#e3ecf8', zorder=0))
ax.set_title('3. FLURRY RUSH from behind', fontsize=10, fontweight='bold')
ax.plot([-1.3, 4.9], [0, 0], color='#5b6b45', lw=1.5)
draw_hero(ax, full(14, dur(14) * 0.2), xoff=3.4, yaw=-30, tint=SLOW)        # its back to the hero
for k, (aid, f, x) in enumerate(((17, 0.22, 0.6), (57, 0.32, 1.15), (17, 0.58, 1.7))):
    draw_hero(ax, full(aid, dur(aid) * f), xoff=x, weapons=DUAL, tint=HERO_BLUE, alpha=0.35 + 0.3 * k, z=3 + 2 * k, glow='#5fb4ff')
for k, (h, r) in enumerate(((0.6, 1.15), (1.15, 1.3), (1.7, 1.05))):
    th = np.linspace(0, 2 * np.pi * 0.85, 80) + k
    ax.plot(1.7 + r * np.cos(th), h + 0.28 * r * np.sin(th), color='#ffe9a8', lw=3, alpha=0.85, zorder=14)
    ax.plot(1.7 + r * np.cos(th), h + 0.28 * r * np.sin(th), color='#fff6d8', lw=8, alpha=0.18, zorder=13)
ax.text(1.8, -0.55, 'Sweeping Strikes\' swirl around the hero, the enemy held in blue\nslow motion, every sword press an instant hit (3 sec)',
        ha='center', va='top', fontsize=8)

# bottom: rules
ax = fig.add_subplot(gs[1, :2]); ax.axis('off')
txt = ("Proposed numbers (for you to change)\n"
       " - one-handers, the guard key, no rage; usable only while an enemy within 10 yards is winding up a heavy blow or\n"
       "   a shadow ball (red glow), or a normal enemy is on guard; the prompt on screen says when\n"
       " - which enemy: the one you are locked on to if it qualifies, otherwise the nearest one that does\n"
       " - the dash: Intercept's animation and sound, its trail in blue, curving around to 1.5 yards behind the enemy\n"
       "   (about 0.4 sec); its wind-up is broken as the Flurry starts (its next heavy blow comes on its normal timer)\n"
       " - Flurry Rush: as now - 3 sec, the enemy stunned in blue slow motion, the screen tinted blue, every press an\n"
       "   instant hit, hands taking turns - plus Sweeping Strikes' swirl around the hero for the whole Flurry\n"
       " - from behind it gets through a normal enemy's guard (and breaks it)\n"
       " - once per wind-up or guard; the old 0.4-sec timing window and the free dash are gone\n\n"
       "To confirm: an elite's or boss's 2-sec counter guard can't be broken by anything - so it does NOT open Dash Step.")
ax.text(0.0, 0.97, txt, va='top', ha='left', fontsize=9.6, color='#222', linespacing=1.5,
        bbox=dict(boxstyle='round,pad=0.8', fc='#f6f4ef', ec='#c9c2b3'))
fig.savefig(OUT, dpi=85)
print(OUT)
