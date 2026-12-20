"""Concept render: the stagger icon - a yellow mark over a staggered enemy, like the hero's blue "!" (TalkToMeBlue)
but its own shape, so a bear, wolf or golem that is down reads at a glance. Three shape options, each in the
TalkToMe gradient yellow (YellowOrange64)."""
import sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/st/stagger_icon.png'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], '/tmp/st/_unused.png']
import importlib.util
spec = importlib.util.spec_from_file_location('rs', os.path.join(HERE, 'render_stagger.py'))
src = open(os.path.join(HERE, 'render_stagger.py')).read().split('\nfig = plt.figure')[0]
ns = {'__file__': os.path.join(HERE, 'render_stagger.py')}
exec(compile(src, 'render_stagger.py', 'exec'), ns)
np = ns['np']; plt = ns['plt']; creature = ns['creature']; draw_hero = ns['draw_hero']; full = ns['full']
DAZED = ns['DAZED']; PLAIN = ns['PLAIN']; DUAL = ns['DUAL']; EN_YAW = ns['EN_YAW']
from matplotlib.patches import Polygon, Circle, Rectangle
from matplotlib.collections import LineCollection

Y1, Y2, EDGE = '#ffe066', '#f0a01e', '#7a4a00'
BL1, BL2, BEDGE = '#9fd2ff', '#2a7de1', '#0b3a75'


def grad_poly(ax, pts, c1=Y1, c2=Y2, ec=EDGE, z=30):
    pts = np.asarray(pts); y0, y1 = pts[:, 1].min(), pts[:, 1].max()
    ax.add_patch(Polygon(pts, fc=c2, ec=ec, lw=1.2, zorder=z))
    top = pts.copy(); top[:, 1] = np.maximum(top[:, 1], (y0 + y1) / 2)        # lighter top half
    ax.add_patch(Polygon(pts[pts[:, 1] >= (y0 + y1) / 2] if False else pts * [1, 1], fc='none', ec=ec, lw=1.2, zorder=z + 2))
    clip = Polygon(pts, transform=ax.transData)
    im = ax.imshow(np.linspace(1, 0, 64)[:, None], extent=(pts[:, 0].min(), pts[:, 0].max(), y0, y1),
                   cmap=__import__('matplotlib.colors', fromlist=['x']).LinearSegmentedColormap.from_list('g', [c2, c1]),
                   zorder=z + 1, aspect='auto')
    im.set_clip_path(clip)


def bang(ax, x, y, s=0.5, blue=False):           # the hero's "!" for comparison
    c1, c2, ec = (BL1, BL2, BEDGE) if blue else (Y1, Y2, EDGE)
    grad_poly(ax, [(x - 0.11 * s, y + 0.2 * s), (x + 0.11 * s, y + 0.2 * s), (x + 0.15 * s, y + s), (x - 0.15 * s, y + s)], c1, c2, ec)
    ax.add_patch(Circle((x, y + 0.06 * s), 0.1 * s, fc=c2, ec=ec, lw=1.2, zorder=31))


def swirl(ax, x, y, s=0.55):                     # A: a dizzy spiral
    t = np.linspace(0, 3.2 * np.pi, 300); r = 0.06 * s + 0.42 * s * t / t.max()
    px, py = x + r * np.cos(t), y + 0.5 * s + r * np.sin(t)
    pts = np.c_[px, py]; seg = np.stack([pts[:-1], pts[1:]], 1)
    ax.add_collection(LineCollection(seg, colors=EDGE, linewidths=7 * s, zorder=29, capstyle='round'))
    cols = plt.get_cmap('YlOrBr')(np.linspace(0.25, 0.5, len(seg)))
    ax.add_collection(LineCollection(seg, colors=cols, linewidths=4.5 * s, zorder=30, capstyle='round'))


def star(ax, x, y, r, z=30):
    a = np.linspace(0, 2 * np.pi, 11)[:-1] + np.pi / 2; rr = np.where(np.arange(10) % 2, 0.42 * r, r)
    grad_poly(ax, np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], z=z)


def star_ring(ax, x, y, s=0.55):                 # B: three stars circling
    ax.add_patch(__import__('matplotlib.patches', fromlist=['x']).Ellipse((x, y + 0.45 * s), 1.5 * s, 0.45 * s, fill=False,
                 ec=Y2, lw=1.5, ls=(0, (4, 3)), zorder=28))
    for k, a in enumerate(np.radians([200, 320, 80])):
        star(ax, x + 0.75 * s * np.cos(a), y + 0.45 * s + 0.22 * s * np.sin(a), 0.2 * s * (1.25 if k == 2 else 1), z=30 + k)


def bolt(ax, x, y, s=0.6):                       # C: a jagged "broken" bolt
    p = np.array([(0.1, 1.0), (-0.28, 0.42), (-0.02, 0.42), (-0.18, 0.0), (0.3, 0.6), (0.04, 0.6), (0.24, 1.0)])
    grad_poly(ax, np.c_[x + (p[:, 0] - 0.03) * s, y + p[:, 1] * s])


OPTS = [('A. Dizzy swirl', swirl), ('B. Circling stars', star_ring), ('C. Broken bolt', bolt)]
BODIES = [('human', None), ('Bear', 'Bear'), ('golem', 'GolemStone'), ('dragon', 'DragonOnyxia')]

fig = plt.figure(figsize=(15, 13))
fig.suptitle('Stagger icon: a yellow mark over any staggered enemy (like your blue "!", its own shape)', fontsize=14, y=0.99)
gs = fig.add_gridspec(4, 5, width_ratios=[1.1, 1, 1, 1, 1], wspace=0.03, hspace=0.18, left=0.02, right=0.98, top=0.94, bottom=0.03)
# left column: the hero's blue "!" for comparison, and the option labels
ax = fig.add_subplot(gs[0, 0]); ax.set_xlim(-1.5, 1.5); ax.set_ylim(-0.3, 3.0); ax.set_aspect('equal'); ax.axis('off')
ax.plot([-1.4, 1.4], [0, 0], color='#5b6b45', lw=1)
draw_hero(ax, full(0, 0.0), xoff=0.0, weapons=DUAL[:1]); bang(ax, 0.0, 2.15, 0.55, blue=True)
ax.set_title('today: your blue "!"\n(Dash Step ready)', fontsize=9)
for r, (label, fn) in enumerate(OPTS):
    ax = fig.add_subplot(gs[r + 1, 0]); ax.set_xlim(-1.5, 1.5); ax.set_ylim(-0.3, 3.0); ax.set_aspect('equal'); ax.axis('off')
    fn(ax, 0.0, 0.9, 1.1); ax.text(0.0, 0.3, label, ha='center', fontsize=12, fontweight='bold')
for c, (label, name) in enumerate(BODIES):
    ax = fig.add_subplot(gs[0, c + 1]); ax.set_xlim(-1.5, 1.5); ax.set_ylim(-0.3, 3.0); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'{label} (staggered, today: no mark)', fontsize=9)
    ax.plot([-1.4, 1.4], [0, 0], color='#5b6b45', lw=1)
    if name is None:
        draw_hero(ax, full(141, 0.2), xoff=0.0, yaw=EN_YAW, tint=DAZED, weapons=DUAL[:1])
    else:
        creature(ax, name, 1, 0.45 if name == 'GolemStone' else 0.3, DAZED)
    for r, (olabel, fn) in enumerate(OPTS):
        ax = fig.add_subplot(gs[r + 1, c + 1]); ax.set_xlim(-1.5, 1.5); ax.set_ylim(-0.3, 3.0); ax.set_aspect('equal'); ax.axis('off')
        ax.plot([-1.4, 1.4], [0, 0], color='#5b6b45', lw=1)
        if name is None:
            draw_hero(ax, full(141, 0.2), xoff=0.0, yaw=EN_YAW, tint=DAZED, weapons=DUAL[:1]); top = 1.35
        else:
            top = creature(ax, name, 1, 0.45 if name == 'GolemStone' else 0.3, DAZED)
        fn(ax, 0.0, min(top, 2.0) + 0.3, 0.55)
fig.text(0.5, 0.005, 'The mark floats over the head and slowly turns (like the "!"); it shows only while the enemy is staggered.',
         ha='center', fontsize=10, color='#555')
fig.savefig(OUT, dpi=72)
print(OUT)
