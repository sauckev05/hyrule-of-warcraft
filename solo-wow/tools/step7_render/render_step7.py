"""Concept render, step 7 (2026-12-20): a boss's attack string - two quick hits with a short red flash each, then
the full heavy blow wind-up - and the 2.5 s winded recovery after it (the hero's opening). Dungeon and world bosses;
raid bosses wait for their weaknesses."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/step7.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

BOSS = (0.55, 0.30, 0.30)          # the boss, tinted
PALE = (0.62, 0.62, 0.66)          # the hero
EN_YAW = 150                       # the boss faces the hero (left)
ONE = [(RIGHT, 1.05, 0.18)]

fig = plt.figure(figsize=(19, 8.2))
fig.suptitle('Step 7: a boss attack string - two quick hits, the heavy blow, then 2.5 s winded (your opening)',
             fontsize=15)

panels = [
    ('1  Quick hit', 'short red flash on the hands (0.5 s)\nthen a fast slash: 10% of your health\nroll, jump, step back or block it',
     lambda ax: (draw_hero(ax, full(16, dur(16) * 0.22), xoff=3.0, yaw=EN_YAW, tint=BOSS, weapons=ONE, glow='#ff6a4a'))),
    ('2  Quick hit', 'a second flash right after (0.5 s)\nanother fast slash: 10%\nsame answers',
     lambda ax: (draw_hero(ax, full(17, dur(17) * 0.30), xoff=3.0, yaw=EN_YAW, tint=BOSS, weapons=ONE, glow='#ff6a4a'))),
    ('3  Heavy blow wind-up', 'the full wind-up, as now (1.6 s):\nglowing hands, body slowly redder\nperfect block, Guard Crush, Dash Step',
     lambda ax: (draw_hero(ax, full(57, dur(57) * 0.30), xoff=3.2, yaw=EN_YAW, tint=(0.78, 0.18, 0.15), weapons=ONE, glow='#ff2a1a'))),
    ('4  The blow lands', '40% of your health + knockdown\nif it connects (unchanged)',
     lambda ax: (draw_hero(ax, full(57, dur(57) * 0.92), xoff=3.0, yaw=EN_YAW, tint=BOSS, weapons=ONE))),
    ('5  Winded - 2.5 s', 'bent over, panting (the Bow clip held halfway)\nno attacks, does not turn to face you:\nfree hits from any side (normal damage)',
     lambda ax: (draw_hero(ax, full(66, dur(66) * 0.55), xoff=3.7, yaw=120, tint=BOSS, weapons=ONE))),
]
hero_pose = [(full(26, 0.3), 'hero steps back'), (full(26, 0.3), 'hero guards'), (full(26, 0.3), ''),
             (full(9, dur(9) * 0.5), 'dodged'), (full(26, 0.3), 'hero hits back (free hits)')]

W = 0.188
for i, (title, text, boss) in enumerate(panels):
    ax = fig.add_axes([0.01 + i * (W + 0.008), 0.33, W, 0.58])
    ax.set_xlim(-0.6, 4.6); ax.set_ylim(-1.2, 2.9); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.plot([-0.5, 4.3], [0, 0], color='#999', lw=1)
    G, lab = hero_pose[i]
    draw_hero(ax, G, xoff=0.6, yaw=-25, tint=PALE, weapons=ONE)
    boss(ax)
    if lab:
        ax.text(0.6, -0.35, lab, ha='center', fontsize=9, color='#333')
    ax.text(3.0, -0.35, 'boss', ha='center', fontsize=9, color='#7a2a2a')
    ax.text(1.9, -1.15, text, ha='center', va='bottom', fontsize=9.5)
    if i == 4:
        for k, (dx, dy) in enumerate([(0.25, 0.25), (0.45, 0.45), (0.25, 0.65)]):
            ax.text(3.6 + dx, 1.7 + dy, '~', fontsize=16, color='#888', rotation=20)

# timeline
ax = fig.add_axes([0.04, 0.03, 0.92, 0.25]); ax.set_xlim(-0.3, 14.2); ax.set_ylim(-1.3, 1.6); ax.axis('off')
ax.set_title('One string, in seconds', fontsize=12)
blocks = [(0.0, 0.5, '#f8c4b4', 'flash'), (0.5, 0.3, '#e06666', 'hit 10%'), (0.8, 0.4, '#eeeeee', ''),
          (1.2, 0.5, '#f8c4b4', 'flash'), (1.7, 0.3, '#e06666', 'hit 10%'), (2.0, 0.6, '#eeeeee', ''),
          (2.6, 1.6, '#f4a6a0', 'heavy blow wind-up 1.6 s'), (4.2, 0.4, '#c0392b', '40%'),
          (4.6, 2.5, '#b6d7a8', 'winded 2.5 s - your opening'),
          (7.1, 6.9, '#f3f3f3', 'chip swings as now until the next string (a string every 10-14 s)')]
for x, w, c, t in blocks:
    ax.add_patch(Rectangle((x, 0), w, 0.9, fc=c, ec='#666', lw=0.8))
    if t:
        ax.text(x + w / 2, 0.45, t, ha='center', va='center', fontsize=8.5 if w < 1 else 9.5)
for x in range(0, 15, 1):
    ax.plot([x, x], [-0.05, -0.15], color='#666', lw=0.8); ax.text(x, -0.35, f'{x}', ha='center', fontsize=8, color='#555')
ax.text(7.0, -1.1, 'Dungeon bosses and world bosses (VanCleef first). Raid bosses keep the single heavy blow until their '
        'weaknesses exist. A stagger or a key-2 break during the string ends it there. No group-fight limit for now.',
        ha='center', fontsize=10, color='#333')

os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.savefig(OUT, dpi=90)
print(OUT)
