"""Concept render: the Spin Attack's charge pose, as Link holds his sword back while it charges. Each option is
one frame of the hero's own clips, held while the sword key is down (the way Earthbreaker's charge holds the Kneel
Smash's raised frame); walking, the upper body holds it over the legs. Letting go: the spin as today."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/spin_charge.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
sys.argv = [sys.argv[0]]
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

# (label, sequence index in the hero's HumanMale.m2, held time s)
OPTS = [('A. Sword drawn back low\n(Attack2H, 2nd variation, 0.73 s)', 97, 0.73),
        ('B. Sword raised back high\n(Special1H wind-up, 0.35 s)', 84, 0.35),
        ('C. Sword cocked back at the shoulder\n(Attack1H, 1st variation, 0.17 s)', 82, 0.17),
        ('D. Sword low across the body\n(Attack2HL wind-up, 0.37 s)', 93, 0.37)]
YAWS = [-35, -100]
fig, axs = plt.subplots(len(YAWS), len(OPTS), figsize=(16, 9))
fig.suptitle('Spin Attack charge pose: held while the sword key charges (pick one)', fontsize=14)
for c, (label, si, t) in enumerate(OPTS):
    G = pose(si, t)
    for r, yaw in enumerate(YAWS):
        ax = axs[r][c]; ax.set_xlim(-1.3, 1.3); ax.set_ylim(-0.2, 2.6); ax.set_aspect('equal'); ax.axis('off')
        ax.plot([-1.2, 1.2], [0, 0], color='#5b6b45', lw=1)
        draw_hero(ax, G, yaw=yaw, weapons=DUAL[:1])
        if r == 0:
            ax.set_title(label, fontsize=10)
fig.text(0.5, 0.02, 'Top: three-quarter view; bottom: from the side. One-handed sword shown; the same pose with a '
         'shield, two one-handers or a two-hander (not Berserker Stance: its charge stays the Earthbreaker raise).',
         ha='center', fontsize=9.5, color='#555')
fig.savefig(OUT, dpi=70)
print(OUT)
