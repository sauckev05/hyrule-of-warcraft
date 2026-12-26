"""Concept render (2026-12-25): making the weapon a raid boss threw away easy to find, 25 yards off, by day and in a dark raid.
Now: Onyxia's heated blade as it is. A: a golden glow, a ring on the ground and a slightly bigger blade. B: A and a tall
pillar of golden light. C: B and a small golden arrow on the ground
before the hero that points to it, wherever the camera looks.
Usage: render_blade_mark.py <out.png>   (needs what key2_render/hero.py needs)"""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/dw/mark.png'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'key2_render')); sys.argv = [sys.argv[0]]
from hero import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Ellipse
from scipy.ndimage import map_coordinates, gaussian_filter
HC, D0 = 2.9, 6.0                                      # the camera's height, and the hero's distance from it (1 unit = 1 yd there)
XL, XR, YB, YT = -4.2, 4.2, -0.55, 4.6
rng = np.random.default_rng(4); N = rng.random((256, 256))
def noise(x, y): return map_coordinates(N, [np.mod(y, 255), np.mod(x, 255)], order=1, mode='wrap')
def at(x, d): s = D0 / d; return x * s, HC - HC * s, s   # a spot on the ground x to the side, d away
def ground(dark):
    w, h = 560, 344; xs = np.linspace(XL, XR, w); ys = np.linspace(YT, YB, h); X, Y = np.meshgrid(xs, ys)
    below = Y < HC - 0.12; d = np.where(below, D0 * HC / np.maximum(HC - Y, 0.12), 150); wx = X * d / D0
    n = .5 * noise(wx * .5 + 40, d * .5) + .3 * noise(wx * 1.7, d * 1.7 + 9) + .2 * noise(wx * 5, d * 5)
    a, b = (np.array([.16, .13, .12]), np.array([.36, .28, .24])) if dark else (np.array([.30, .34, .16]), np.array([.62, .55, .33]))
    im = a + (b - a) * n[..., None]; fog = np.clip((d - 20) / 110, 0, 1)[..., None]
    far = np.array([.10, .08, .10]) if dark else np.array([.66, .74, .80])
    im = im * (1 - fog) + far * fog
    m = .5 + .5 * noise(X * 2.2 + 90, X * 0); wall = Y < HC + .1 + (.9 if dark else .45) * m
    sky = (np.array([.06, .05, .07]) + (Y[..., None] - HC) * .01) if dark else (np.array([.56, .70, .86]) + (Y[..., None] - HC) * .03)
    hill = np.array([.14, .11, .12]) if dark else np.array([.40, .46, .34])
    top = np.where((wall)[..., None], hill * (.75 + .5 * noise(X * 9, Y * 9))[..., None], sky)
    return np.clip(np.where(below[..., None], im, top), 0, 1)
def blade(ax, x, d, big):
    X, Y, s = at(x, d); L = 1.75 * big * s; lean = .16
    p = lambda k, off=0: (X + lean * L * k + off, Y + L * k)
    w = .10 * big * s
    ax.add_patch(Polygon([p(0, -w), p(.62, -w), p(.62, w), p(0, w)], closed=True, fc='#a8663a', ec='#6e4022', lw=.5, zorder=8))
    ax.add_patch(Polygon([p(.62, -w * 3), p(.68, -w * 3), p(.68, w * 3), p(.62, w * 3)], closed=True, fc='#8a6a34', ec='none', zorder=9))
    ax.plot(*zip(p(.68), p(.98)), color='#4a3423', lw=2.2 * big, zorder=9)
    return X + lean * L * .5, Y + L * .5, X, Y, s
def soft(ax, X, Y, rx, ry, rgb, peak, z):
    q = np.linspace(-1, 1, 81); r = np.hypot(*np.meshgrid(q, q)); im = np.zeros((81, 81, 4)); im[..., :3] = rgb; im[..., 3] = peak * np.clip(1 - r, 0, 1) ** 1.6
    ax.imshow(im, extent=(X - rx, X + rx, Y - ry, Y + ry), zorder=z, aspect='auto', interpolation='bilinear')
def scene(ax, dark, kind):
    ax.imshow(ground(dark), extent=(XL, XR, YB, YT), zorder=0, aspect='auto', interpolation='bilinear')
    bx, bd = 10.5, D0 + 23; gold = (1.0, .80, .30); big = 1.0 if kind == 'now' else 1.35
    mx, my, gx, gy, s = blade(ax, bx, bd, big)
    if kind != 'now':
        soft(ax, mx, my, .55, .75, gold, .85, 7); soft(ax, gx, gy, 3.2 * s, 1.1 * s, gold, .8, 6)
        for k, al in ((1, .95), (.72, .5)): ax.add_patch(Ellipse((gx, gy), 5.0 * s * k, 1.5 * s * k, fc='none', ec=gold, lw=2, alpha=al, zorder=7))
    if kind in 'BC' and kind != 'now':
        im = np.zeros((120, 41, 4)); im[..., :3] = (1, .86, .45); u = np.abs(np.linspace(-1, 1, 41)); v = np.linspace(1, 0, 120)
        im[..., 3] = .92 * np.clip(1 - u, 0, 1)[None] ** 1.1 * np.clip(1 - v, 0, 1)[:, None] ** .8
        ax.imshow(im, extent=(gx - 1.15 * s, gx + 1.15 * s, gy, gy + 11 * s), zorder=6.5, aspect='auto', interpolation='bilinear')
    hx = -1.5
    if kind == 'C':
        a = np.arctan2(bd - D0, bx - hx); u = np.array([np.cos(a), np.sin(a)]); q = np.array([-u[1], u[0]])
        pts = [2.2 * u + .62 * q, 4.6 * u, 2.2 * u - .62 * q, 2.75 * u]
        g = [at(hx + p[0], D0 + p[1])[:2] for p in pts]
        ax.add_patch(Polygon(g, closed=True, fc=gold, ec='#7a5410', lw=1.2, alpha=.95, zorder=2.5))
    draw_hero(ax, pose(find_run(), .2), xoff=hx, yaw=90, weapons=[(RIGHT, .38, .12)], tint=(.50, .52, .60) if dark else (.66, .68, .76), z=10)
    ax.set_xlim(XL, XR); ax.set_ylim(YB, YT); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
def find_run(): return [i for i, s in enumerate(seqs) if s['aid'] == 5][0]
if __name__ == '__main__':
    K = [('now', 'Now'), ('A', 'A: glow and ring'), ('B', 'B: glow, ring and pillar of light'), ('C', 'C: B and an arrow that points to it (my pick)')]
    fig, ax = plt.subplots(4, 2, figsize=(13, 17)); fig.suptitle('Finding your weapon, 25 yards away (concept)', fontsize=18)
    for r, (k, t) in enumerate(K):
        for c, dark in enumerate((False, True)):
            scene(ax[r, c], dark, k); ax[r, c].set_title(t + (' - dark raid' if dark else ' - daylight'), fontsize=12.5)
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(OUT, dpi=72); print(OUT)
