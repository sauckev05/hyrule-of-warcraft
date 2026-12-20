"""Concept render: walking backwards while facing the enemy (or the locked target), the sword key's normal swings
become stabs. Lower body: WalkBackwards (13); upper body: the hero's own Attack1HPierce (85), and with two
one-handers the second swing is the off hand's AttackOffPierce (88). Compared with today's right slash (Attack1H 17)."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/backpedal_stab.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'key2_render'))
from hero import *          # draw_hero, hybrid, dur, DUAL, ...
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROWS = [('today: backing off + the right slash (Attack1H)', 17, DUAL[:1]),
        ('new: backing off + a stab (Attack1HPierce)', 85, DUAL[:1]),
        ('new, two one-handers, 2nd swing: the off-hand stab (AttackOffPierce)', 88, DUAL)]
FR = [0.0, 0.35, 0.5, 0.65, 0.9]
fig, axs = plt.subplots(len(ROWS), len(FR), figsize=(15, 10.5))
fig.suptitle('Walking backwards facing the enemy: the sword key stabs instead of slashing', fontsize=14)
wb = dur(13)
for r, (label, aid, weapons) in enumerate(ROWS):
    d = dur(aid)
    for c, f in enumerate(FR):
        ax = axs[r][c]; ax.set_xlim(-1.4, 1.4); ax.set_ylim(-0.2, 2.4); ax.set_aspect('equal'); ax.axis('off')
        ax.plot([-1.3, 1.3], [0, 0], color='#5b6b45', lw=1)
        G = hybrid(13, (f * d) % wb, aid, f * d)
        draw_hero(ax, G, yaw=-35, weapons=weapons)
        ax.annotate('', xy=(-1.15, 0.12), xytext=(-0.55, 0.12), arrowprops=dict(arrowstyle='->', color='#888'))
        if c == 0:
            ax.text(-1.35, 2.3, label, fontsize=10, fontweight='bold', va='top')
        ax.text(0, -0.15, f'{f * d:.2f} s', ha='center', fontsize=8, color='#666')
fig.text(0.5, 0.01, 'The hero faces right (the enemy); the grey arrow is the way he is backing off. Walking forward, '
         'sideways or standing: the slashes as today. The third combo strike stays the special strike.',
         ha='center', fontsize=10, color='#555')
fig.savefig(OUT, dpi=70)
print(OUT)
