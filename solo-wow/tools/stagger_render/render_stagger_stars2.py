"""Concept render (stagger fix, 2026-12-20): the stagger stars at their new size - each star about as tall as the
hero's blue "!" - floating at the enemy's standing height (its collision height + a margin) instead of riding its
head point, so a golem's death-fall pose no longer sinks them into its body."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/stagger_stars2.png'
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'render_stagger_icon.py')).read().split('\nOPTS = [')[0]
ns = {'__file__': os.path.join(HERE, 'render_stagger_icon.py')}
sys.argv = [sys.argv[0], '/tmp/st/_unused.png']
exec(compile(src, 'render_stagger_icon.py', 'exec'), ns)
np = ns['np']; plt = ns['plt']; creature = ns['creature']; draw_hero = ns['draw_hero']; full = ns['full']
DAZED = ns['DAZED']; PLAIN = ns['PLAIN']; DUAL = ns['DUAL']; EN_YAW = ns['EN_YAW']
star_ring = ns['star_ring']; bang = ns['bang']

OLD_S, NEW_S = 0.55, 1.05        # ring scale in the plot: today's model, and ~1.9x (each star as tall as the "!")
fig, axs = plt.subplots(1, 4, figsize=(17, 6.2))
fig.suptitle('Stagger stars fix: bigger, and fixed above the enemy (not on its head point)', fontsize=14)
for ax in axs:
    ax.set_xlim(-1.7, 1.7); ax.set_ylim(-0.3, 3.4); ax.set_aspect('equal'); ax.axis('off')
    ax.plot([-1.6, 1.6], [0, 0], color='#5b6b45', lw=1)
ax = axs[0]
draw_hero(ax, full(0, 0.0), xoff=0.0, weapons=DUAL[:1]); bang(ax, 0.0, 2.15, 0.55, blue=True)
ax.set_title('your blue "!" (size reference)', fontsize=10)
ax = axs[1]
stand = creature(ax, 'GolemStone', 0, 0.0, PLAIN)
down = creature(ax, 'GolemStone', 1, 0.45, DAZED) if False else None
ax.cla(); ax.set_xlim(-1.7, 1.7); ax.set_ylim(-0.3, 3.4); ax.set_aspect('equal'); ax.axis('off'); ax.plot([-1.6, 1.6], [0, 0], color='#5b6b45', lw=1)
top_down = creature(ax, 'GolemStone', 1, 0.45, DAZED)
star_ring(ax, 0.15, top_down - 0.55, OLD_S)
ax.set_title('today: small stars on the head point\n(the down pose sinks them into the body)', fontsize=10)
ax = axs[2]
creature(ax, 'GolemStone', 1, 0.45, DAZED)
star_ring(ax, 0.0, stand + 0.15, NEW_S)
ax.set_title('new: golem down - bigger stars stay\nat its standing height + a little', fontsize=10)
ax = axs[3]
draw_hero(ax, full(141, 0.2), xoff=0.0, yaw=EN_YAW, tint=DAZED, weapons=DUAL[:1])
star_ring(ax, 0.0, 1.95, NEW_S)
ax.set_title('new: a human enemy down (kneel)', fontsize=10)
fig.text(0.5, 0.02, 'The three stars circle slowly (one turn about every 4.6 s) and show only while the enemy is staggered.',
         ha='center', fontsize=10, color='#555')
fig.savefig(OUT, dpi=72)
print(OUT, stand, top_down)
