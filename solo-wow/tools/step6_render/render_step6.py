"""Concept render, step 6 (2026-12-20): the perfect block, spell bounce and casters keeping their distance as built,
and the Spin Attack's charge pose with the Sharpened shine on the sword and the cape flapping as in the plunge."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/step6.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon

fig = plt.figure(figsize=(17, 11))
fig.suptitle('Step 6 as built: perfect block, spell bounce, casters keep their distance, Spin Attack charge',
             fontsize=14)

# 1 - perfect block timing
ax = fig.add_axes([0.04, 0.55, 0.44, 0.36]); ax.set_xlim(-2.0, 0.6); ax.set_ylim(-1.6, 2.2); ax.axis('off')
ax.set_title('Perfect block: shield up in the last 0.4 s before a heavy blow lands', fontsize=11)
ax.add_patch(Rectangle((-1.6, 1.1), 1.6, 0.35, fc='#f4c7c3', ec='#b03a2e'))
ax.text(-0.8, 1.275, 'elite winds up (hands glowing red, 1.6 s)', ha='center', va='center', fontsize=9)
ax.add_patch(Rectangle((-0.4, 0.35), 0.4, 0.45, fc='#ffd966', ec='#b7950b'))
ax.text(-0.2, 0.575, 'perfect\n0.4 s', ha='center', va='center', fontsize=9, fontweight='bold')
ax.add_patch(Rectangle((-1.6, 0.35), 1.2, 0.45, fc='#cfe2f3', ec='#3d85c6'))
ax.text(-1.0, 0.575, 'shield raised earlier: a normal block', ha='center', va='center', fontsize=9)
ax.plot([0, 0], [-0.2, 1.6], color='#b03a2e', lw=2); ax.text(0.03, 1.6, 'the blow lands', color='#b03a2e', fontsize=9)
ax.plot([-1.8, 0.4], [0.2, 0.2], color='#888', lw=1)
for x, t in [(-1.6, '-1.6 s'), (-0.4, '-0.4 s'), (0, '0')]:
    ax.text(x, 0.05, t, ha='center', va='top', fontsize=8, color='#555')
rows = [('perfect block, heavy blow', 'elite: staggered (3 s)   dungeon boss: meter +50 and the short stun   normal enemy: the short stun'),
        ('perfect block, shadow ball', 'just blocked - all of it, no stagger'),
        ('normal block (either)', 'blocked, as now (heavy blow: the 2 s short stun)'),
        ('counterattack', 'none - removed')]
for i, (k, v) in enumerate(rows):
    ax.text(-1.95, -0.35 - i * 0.3, k + ':', fontsize=9, fontweight='bold')
    ax.text(-0.95, -0.35 - i * 0.3, v, fontsize=9)

# 2 - spell bounce
ax = fig.add_axes([0.53, 0.55, 0.44, 0.36]); ax.set_xlim(0, 10); ax.set_ylim(-3.2, 3.2); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Spell bounce: swing the sword in the last 0.4 s before a projectile reaches you', fontsize=11)
ax.add_patch(Circle((1.2, 0), 0.45, fc='#d5a6bd', ec='#741b47')); ax.text(1.2, -0.8, 'caster\n(hands red while casting)', ha='center', va='top', fontsize=8)
ax.add_patch(Circle((8.6, 0), 0.45, fc='#a4c2f4', ec='#1c4587')); ax.text(8.6, -0.8, 'hero swings', ha='center', va='top', fontsize=8)
ax.add_patch(FancyArrowPatch((1.8, 0.35), (8.0, 0.35), arrowstyle='-|>', mutation_scale=16, color='#741b47', lw=1.5))
ax.text(4.9, 0.6, 'Frostbolt / Fireball / Shadow Bolt / shadow ball', ha='center', fontsize=8, color='#741b47')
ax.add_patch(FancyArrowPatch((8.0, -0.35), (1.8, -0.35), arrowstyle='-|>', mutation_scale=16, color='#1c4587', lw=2.2))
ax.text(4.9, -0.75, '"Bounced it back!" - flies back, hits the caster hard', ha='center', fontsize=8, color='#1c4587')
ax.text(5.0, -1.6, 'the caster loses 25% of its health (elite 10%, boss 5%); an elite is staggered,\n'
        'a dungeon boss\'s meter +50; the hero takes nothing. Facing it, a weapon in hand.', ha='center', fontsize=9)

# 3 - caster spacing (top-down)
ax = fig.add_axes([0.04, 0.05, 0.44, 0.42]); ax.set_xlim(-20, 24); ax.set_ylim(-17, 17); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Casters keep their distance (seen from above)', fontsize=11)
ax.add_patch(Circle((0, 0), 35 * 0.42, fill=False, ls='--', ec='#999'))
ax.text(0, 35 * 0.42 + 0.5, 'leash: 35 yd from where its fight began (drawn small)', ha='center', fontsize=8, color='#777')
ax.add_patch(Circle((-6, 0), 0.9, fc='#a4c2f4', ec='#1c4587')); ax.text(-6, -1.8, 'hero closes\nin (7 yd)', ha='center', va='top', fontsize=8)
ax.add_patch(Circle((0, 0), 0.9, fc='#d5a6bd', ec='#741b47')); ax.text(0, 1.3, 'caster', ha='center', fontsize=8)
ax.add_patch(FancyArrowPatch((1, 0), (11.5, 0), arrowstyle='-|>', mutation_scale=14, color='#bbb', ls='--'))
ax.text(13.5, 1.0, 'blocked: an idle pack there', fontsize=8, color='#999')
for dx, dy in [(13, -1.5), (14, 1), (15.5, -0.3)]:
    ax.add_patch(Circle((dx, dy), 0.8, fc='#eee', ec='#999'))
ang = -0.5; tx, ty = 12 * np.cos(ang), 12 * np.sin(ang)
ax.add_patch(FancyArrowPatch((0.9, -0.5), (tx, ty), arrowstyle='-|>', mutation_scale=16, color='#741b47', lw=2))
ax.add_patch(Circle((tx, ty), 0.9, fc='#d5a6bd', ec='#741b47', alpha=0.6))
ax.text(tx + 1.3, ty - 0.6, 'backs off 12 yd,\nthen stands and casts', fontsize=8)
ax.text(-19, -13.5, 'Not bosses. 5 s before it backs off again. Out of mana (under 10%), out of sight or the hero\n'
        'over 30 yd away: it comes back to fight - out of mana, in melee at half damage.', fontsize=9)

# 4 - spin charge pose with shine and cape
ax = fig.add_axes([0.55, 0.05, 0.4, 0.42]); ax.set_xlim(-1.4, 1.4); ax.set_ylim(-0.15, 2.4); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Spin Attack charge: pose A + sharpening-stone shine + cape flapping', fontsize=11)
ax.plot([-1.3, 1.3], [0, 0], color='#5b6b45', lw=1)
G = pose(97, 0.73)
cape = Polygon([(0.05, 1.55), (-0.15, 1.5), (-0.75, 1.05), (-0.95, 0.75), (-0.55, 0.9), (-0.35, 1.0)],
               fc='#7f1d1d', ec='#4a0f0f', alpha=0.85, zorder=0)
ax.add_patch(cape)
for k, (x0, y0) in enumerate([(-0.85, 0.95), (-1.0, 0.8)]):
    ax.plot([x0, x0 - 0.15], [y0, y0 + 0.05], color='#999', lw=1)
draw_hero(ax, G, yaw=-35, weapons=DUAL[:1])
for (x, y, r) in [(-0.95, 0.66, 0.06), (-1.12, 0.62, 0.045), (-0.78, 0.7, 0.035)]:
    a = np.linspace(0, 2 * np.pi, 9)[:-1]; rr = np.where(np.arange(8) % 2, r * 0.35, r)
    ax.add_patch(Polygon(np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], fc='#fffbe6', ec='#e8c547', zorder=40))
ax.text(0, 2.25, 'held while the sword key charges (rage enough, or no charge at all)', ha='center', fontsize=9)
ax.text(0, -0.1, 'shine: the Sharpened glow on the blade (stock ItemVisual 28); cape: the plunge\'s run flap',
        ha='center', va='top', fontsize=8.5, color='#555')
fig.savefig(OUT, dpi=68)
print(OUT)
