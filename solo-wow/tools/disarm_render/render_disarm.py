"""Concept render (2026-12-21): disarm and dagger mode - the small dagger slot beside the weapons, dagger mode (no
stance, no shield, fast 1.50 swings, rolls), a raid boss's disarm (the sword thrown 25 yd, stuck in the ground and
glowing; the hero at 50% speed until 20 dagger hits stagger the boss), and the trigger ladder."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/disarm.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Ellipse

PALE = (0.62, 0.62, 0.66)
BOSS = (0.55, 0.30, 0.30)
DAGGER = [(RIGHT, 0.7, 0.12)]
SWORD = [(RIGHT, 1.05, 0.18)]

fig = plt.figure(figsize=(19, 10.5))
fig.suptitle('Disarm and dagger mode: the small dagger slot, fighting with the dagger, and a raid boss\'s disarm',
             fontsize=15)

# 1. the character screen's weapon row with the small dagger slot
ax = fig.add_axes([0.01, 0.50, 0.30, 0.42]); ax.set_xlim(0, 10); ax.set_ylim(0, 7); ax.axis('off')
ax.set_title('1  The dagger slot (character screen)', fontsize=12, fontweight='bold')
ax.add_patch(FancyBboxPatch((0.3, 1.2), 9.4, 4.6, boxstyle='round,pad=0.1', fc='#2b2418', ec='#8a7a55', lw=2))
for i, (lab, big) in enumerate([('Main hand', True), ('Off hand', True), ('Ranged', True), ('Dagger', False)]):
    s = 1.6 if big else 1.0
    x = 0.9 + i * 2.25; y = 3.2 + (1.6 - s) / 2
    ax.add_patch(Rectangle((x, y), s, s, fc='#111' if big else '#1d1d28', ec='#e0c060' if not big else '#777', lw=2.2 if not big else 1.2))
    ax.text(x + s / 2, y - 0.35, lab, ha='center', va='top', color='#ddd', fontsize=9)
    if lab == 'Dagger':
        ax.plot([x + 0.2, x + 0.8], [y + 0.2, y + 0.8], color='#d8dce2', lw=3)
        ax.plot([x + 0.12, x + 0.3], [y + 0.12, y + 0.3], color='#6b4a2a', lw=4)
ax.text(5.0, 0.55, 'small like the ammo slot - any dagger in the game; daggers can no longer go in a hand',
        ha='center', fontsize=9.5)
ax.text(8.15, 5.25, 'NEW', color='#e0c060', fontsize=9, fontweight='bold', ha='center')

# 2. dagger mode
ax = fig.add_axes([0.33, 0.50, 0.33, 0.42]); ax.set_xlim(-0.8, 4.6); ax.set_ylim(-1.0, 2.9); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('2  Dagger mode - no stance, no shield', fontsize=12, fontweight='bold')
ax.plot([-0.7, 4.5], [0, 0], color='#999', lw=1)
draw_hero(ax, full(16, dur(16) * 0.40), xoff=0.6, yaw=-25, tint=PALE, weapons=DAGGER)
draw_hero(ax, full(9, dur(9) * 0.4), xoff=3.3, yaw=150, tint=BOSS, weapons=SWORD)
for k in range(3):
    ax.annotate('', xy=(1.55 + 0.12 * k, 1.3 - 0.15 * k), xytext=(1.2 + 0.12 * k, 1.55 - 0.15 * k),
                arrowprops=dict(arrowstyle='->', color='#c08a2a', lw=1.4))
ax.text(1.9, -0.75, 'fast dagger swings (1.50 speed, 45% faster than 2.70)\nand rolls only: no charge attacks, no key 2, no bow, no stance\n'
        'his stance comes back with his weapon', ha='center', fontsize=9.5)

# 3. a raid boss's disarm
ax = fig.add_axes([0.68, 0.50, 0.31, 0.42]); ax.set_xlim(-1, 10.2); ax.set_ylim(-1.2, 3.3); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('3  Raid boss disarm (80 / 60 / 40 / 20% health)', fontsize=12, fontweight='bold')
ax.plot([-0.9, 9.4], [0, 0], color='#999', lw=1)
draw_hero(ax, full(4, dur(4) * 0.3), xoff=1.4, yaw=-90, tint=PALE, weapons=DAGGER)
ax.text(1.4, -0.4, 'hero at 50% speed', ha='center', fontsize=9)
# the sword stuck in the ground, glowing
sx = 7.9
for w, al in ((22, 0.08), (14, 0.15), (8, 0.3)):
    ax.plot([sx, sx + 0.15], [0.0, 1.25], color='#7fd8ff', lw=w, alpha=al, solid_capstyle='round')
ax.plot([sx, sx + 0.15], [-0.05, 1.05], color='#d8dce2', lw=4, solid_capstyle='round')
ax.plot([sx + 0.0, sx + 0.3], [1.02, 1.08], color='#c9a54a', lw=4)
ax.plot([sx + 0.13, sx + 0.18], [1.08, 1.4], color='#6b4a2a', lw=5)
ax.add_patch(Ellipse((sx + 0.05, 0.0), 1.0, 0.18, fc='#7fd8ff', alpha=0.25))
ax.text(sx, -0.45, 'your sword, 25 yd away\n(both weapons for dual wield)', ha='center', fontsize=9)
ax.annotate('', xy=(sx - 0.7, 0.6), xytext=(2.4, 0.6), arrowprops=dict(arrowstyle='->', color='#888', lw=1.2, ls='--'))
ax.text(4.9, 0.85, 'walk over to pick it up', ha='center', fontsize=9, color='#555')
ax.text(4.3, 2.55, '20 dagger hits on the boss  ->  recovery stagger  ->  full speed again', ha='center', fontsize=9.5,
        bbox=dict(fc='#fff6d8', ec='#c9a54a'))
ax.text(4.3, -1.15, 'a second raid stagger, from its weakness item, comes later', ha='center', fontsize=9, color='#555')

# 4. the trigger ladder + safety rules
ax = fig.add_axes([0.04, 0.03, 0.92, 0.40]); ax.set_xlim(0, 20); ax.set_ylim(0, 8); ax.axis('off')
ax.set_title('4  Who disarms you, and when', fontsize=12, fontweight='bold')
rows = [('Enemy', 'Disarms when', 'Chance', 'Weapon back'),
        ('Raid boss', 'at 80%, 60%, 40%, 20% health: sword thrown 25 yd', 'always', 'stagger it with 20 dagger hits, then pick it up'),
        ('Dungeon boss', 'its heavy blow or shadow ball lands on you', 'always', 'after 10 s, by itself'),
        ('Elite', 'its heavy blow or shadow ball lands on you', '25%', 'after 10 s, by itself'),
        ('Normal enemy', 'a critical hit on you', '1%, once a fight', 'after 10 s, by itself')]
cols = [0.3, 3.6, 12.3, 14.9]
for r, row in enumerate(rows):
    y = 7.0 - r * 1.05
    if r == 0:
        ax.add_patch(Rectangle((0.2, y - 0.45), 19.6, 0.9, fc='#e8e2d0', ec='none'))
    for c, cell in enumerate(row):
        ax.text(cols[c], y, cell, va='center', fontsize=10.5, fontweight='bold' if r == 0 or c == 0 else 'normal')
    ax.plot([0.2, 19.8], [y - 0.5, y - 0.5], color='#ccc', lw=0.8)
ax.text(10, 1.1, 'Never again while already disarmed  -  30 s safe after getting the weapon back  -  in a boss string only the '
        'heavy blow can disarm  -  the weapon also comes back on death or when the fight ends', ha='center', fontsize=10)
ax.text(10, 0.3, 'A new hero starts at level 1 with only a dagger (no sword, no shield) and fights in dagger mode until he '
        'equips his first main-hand weapon', ha='center', fontsize=10, color='#444')

os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.savefig(OUT, dpi=85)
print(OUT)
