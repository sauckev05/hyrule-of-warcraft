"""Valemont iron door texture: hammered dark iron, riveted frame, bevelled panels with a gold-inlaid gothic lozenge,
riveted posts. Painted onto the Blackrock iron door's tiling panel layout (one panel tile + a post strip)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
N = 512; rng = np.random.default_rng(7)
def noise(scale, octaves=4):
    out = np.zeros((N, N))
    for o in range(octaves):
        s = max(2, int(N / (scale * 2 ** o))); g = rng.random((s + 1, s + 1))
        im = Image.fromarray((g * 255).astype('uint8')).resize((N + N // s, N + N // s), Image.BICUBIC).crop((0, 0, N, N))
        out += np.asarray(im) / 255.0 / 2 ** o
    return out / out.max()
hammer = noise(6) * 0.6 + noise(24) * 0.4                 # dents
grain = noise(64, 2)
IRON = np.array([0.20, 0.19, 0.22]); IRON_D = np.array([0.11, 0.10, 0.13]); GOLD = np.array([0.80, 0.60, 0.26])
img = np.zeros((N, N, 3)); X, Y = np.meshgrid(np.arange(N) / N, np.arange(N) / N)
def P(v): return int(round(v * N))
# regions (u, v in the texture): panel face, bevels, frame band, post strip
panel = (X >= 0.25) & (X < 0.745) & (Y >= 0.245) & (Y < 0.745)
bev = (X >= 0.132) & (X < 0.745) & (Y >= 0.132) & (Y < 0.865) & ~panel
post = X >= 0.745
frame = ~panel & ~bev & ~post
# base: hammered iron, a little violet in the shadows
base = IRON[None, None] * (0.75 + 0.5 * hammer[..., None]) + (grain[..., None] - 0.5) * 0.04
img[:] = base
# bevels: lit from the top-left, darker bottom-right (brushed along their length)
brushX = noise(80, 1); brushY = brushX.T
top = bev & (Y < 0.245); bot = bev & (Y >= 0.745); lef = bev & (X < 0.25) & ~top & ~bot
img[top] *= 1.35; img[lef] *= 1.2; img[bot] *= 0.7
img[bev] += ((np.where(top | bot, brushX, brushY)[bev] - 0.5) * 0.06)[:, None]
# panel: slightly darker, a gold-inlaid border line and a gothic lozenge with a quatrefoil
img[panel] *= 0.85
im = Image.fromarray((np.clip(img, 0, 1) * 255).astype('uint8')); d = ImageDraw.Draw(im)
g = tuple(int(c * 255) for c in GOLD); gd = tuple(int(c * 255 * 0.55) for c in GOLD)
x0, y0, x1, y1 = P(0.25), P(0.245), P(0.745), P(0.745); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = (x1 - x0) / 2
d.rectangle((x0 + 14, y0 + 14, x1 - 14, y1 - 14), outline=gd, width=3)                         # inlaid border
d.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), outline=(20, 18, 24), width=1)
loz = [(cx, cy - r * 0.68), (cx + r * 0.52, cy), (cx, cy + r * 0.68), (cx - r * 0.52, cy)]
d.polygon(loz, outline=g); d.line(loz + [loz[0]], fill=g, width=4)
inner = [(cx, cy - r * 0.55), (cx + r * 0.40, cy), (cx, cy + r * 0.55), (cx - r * 0.40, cy)]
d.line(inner + [inner[0]], fill=gd, width=2)
for ang in range(4):                                                                             # quatrefoil
    a = ang * np.pi / 2; px, py = cx + np.cos(a) * r * 0.13, cy + np.sin(a) * r * 0.13; rr = r * 0.14
    d.ellipse((px - rr, py - rr, px + rr, py + rr), outline=g, width=3)
d.ellipse((cx - r * 0.07, cy - r * 0.07, cx + r * 0.07, cy + r * 0.07), fill=gd, outline=g, width=2)
for (ax, ay) in ((x0 + 30, y0 + 30), (x1 - 30, y0 + 30), (x0 + 30, y1 - 30), (x1 - 30, y1 - 30)):  # corner fleurons
    d.polygon([(ax, ay - 9), (ax + 9, ay), (ax, ay + 9), (ax - 9, ay)], fill=gd, outline=g)
def rivet(x, y, rr=7):
    d.ellipse((x - rr - 2, y - rr + 1, x + rr, y + rr + 3), fill=(12, 11, 14))                   # shadow
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(70, 66, 74), outline=(30, 28, 34))
    d.ellipse((x - rr * 0.6, y - rr * 0.7, x + rr * 0.1, y), fill=(140, 134, 146))                 # highlight
# rivets along the middle of the frame band (it tiles onto the next panel's band)
fb = P(0.066)
for t in np.linspace(0.06, 0.94, 9): rivet(P(t * 0.745), fb); rivet(P(t * 0.745), N - fb + 4)
for t in np.linspace(0.18, 0.82, 6): rivet(fb, P(t))
# the post strip: vertical bands with brass-capped rivets
px0 = P(0.745); d.line((px0 + 2, 0, px0 + 2, N), fill=(10, 9, 12), width=3)
for t in np.linspace(0.05, 0.95, 8):
    y = P(t); d.rectangle((px0 + 6, y - 10, N - 4, y + 10), fill=(42, 40, 46), outline=(18, 16, 20))
    for xx in (P(0.80), P(0.87), P(0.94)):
        d.ellipse((xx - 5, y - 5, xx + 5, y + 5), fill=gd, outline=(40, 30, 14)); d.ellipse((xx - 3, y - 4, xx, y - 1), fill=g)
im = im.filter(ImageFilter.UnsharpMask(1, 40, 2))
# rust-dark grime in the corners of the bevels and a light worn edge on the frame
a = np.asarray(im).astype(float) / 255
edge = np.zeros((N, N)); edge[(np.abs(Y - 0.132) < 0.006) | (np.abs(X - 0.132) < 0.006)] = 1
a = a * (1 + 0.25 * edge[..., None])
im = Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
im.save('/tmp/wmo/vdoor/VM_IRONDOOR.png'); print('ok')
