"""Take the purple out of the manor's outside: the hall, main house and Neli's wing use Stormwind wall/timber/trim textures that
were tinted bright violet. Re-tint them from their own brightness to the stable's look (dark weathered timber, warm grey plaster),
give the windows a warm lit glow, turn the light-pink house roof into the stable's deep purple roof, and give the hall's
stained glass jewel colours. The house/wing interior walls, trim and ceilings get the same palette; the checker floor,
carpet runner and banners stay purple as accents. Roofs already deep purple, and the stable/tower/wall textures are left as they are.

python3 recolor_exterior.py <dir with the installed VM_*.blp> <out dir>
"""
import sys, os, colorsys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textures as T

WALLS = ['MM_STRMWND_WALL_02', 'MM_STRMWND_WALL_03', 'MM_STRMWND_WALL_04', 'MM_STRMWND_WALL_06',
         'MM_STRMWND_SUPPORTS_01', 'MM_STRMWND_TRIM_01', 'MM_STRMWND_TRIM_02',
         # the house/wing interiors (they also show on parts of the outside walls)
         'MM_STRMWND_INT_WALL_01', 'MM_STRMWND_INT_WALL_02', 'MM_STRMWND_INT_TRIM_01',
         'MM_STRMWND_INT_CEILING_01', 'MM_STRMWND_INT_CEILING_02', 'MM_STRMWND_INT_FLOOR_02']
WINDOWS = ['MM_STRMWND_WINDOWS_01', 'MM_DUSKWOOD_WND_EXT__01']
ROOFS = {'MM_STRMWND_HROOF_02': 'MM_DUSKWOOD_ROOF_01'}        # recolour -> to match this one
GLASS = 'STAINEDGLASS'

WOOD = np.array([0.40, 0.31, 0.24])        # timber, like the stable in Elwynn light
PLASTER = np.array([0.50, 0.47, 0.43])     # warm grey plaster / stone
ALL_TIMBER = {'MM_STRMWND_SUPPORTS_01', 'MM_STRMWND_TRIM_01', 'MM_STRMWND_INT_TRIM_01', 'MM_STRMWND_INT_CEILING_01',
              'MM_STRMWND_INT_CEILING_02', 'MM_STRMWND_INT_FLOOR_02'}   # posts and beams: wood all over

def load(d, n):
    return np.asarray(Image.open(os.path.join(d, 'VM_%s.blp' % n)).convert('RGBA')).astype(np.float32) / 255.0

def level(a):
    """brightness of the old purple pixel, 0..1 (all old tints were proportional to the original luminance)"""
    return a[..., :3].mean(-1)

def walls(a, timber=False):
    L = level(a); Ln = L / max(np.percentile(L, 99), 1e-3)
    t = np.clip((Ln - 0.45) / 0.4, 0, 1); t = t * t * (3 - 2 * t)                 # dark = timber, bright = plaster
    if timber: t = t * 0
    col = WOOD[None, None] * (1 - t[..., None]) + PLASTER[None, None] * t[..., None]
    out = col * (0.18 + 0.80 * Ln[..., None] ** 1.35)
    a = a.copy(); a[..., :3] = np.clip(out, 0, 1); return a

def windows(a):
    L = level(a); Ln = L / max(np.percentile(L, 99), 1e-3)
    pane = np.clip((Ln - 0.45) / 0.3, 0, 1)[..., None]
    frame = WOOD[None, None] * (0.25 + 0.9 * Ln[..., None])
    glow = np.array([1.0, 0.78, 0.45])[None, None] * (0.45 + 0.55 * Ln[..., None])   # warm candle-lit glass
    a = a.copy(); a[..., :3] = np.clip(frame * (1 - pane) + glow * pane, 0, 1); return a

def roof(a, ref):
    L = level(a); target = ref[..., :3].reshape(-1, 3).mean(0); tl = target.mean()
    out = (L / L.mean())[..., None] * target[None, None] * (tl / target.mean())
    a = a.copy(); a[..., :3] = np.clip(out, 0, 1); return a

JEWEL = [(0.62, 0.08, 0.10), (0.10, 0.22, 0.62), (0.85, 0.62, 0.12), (0.10, 0.45, 0.22), (0.45, 0.15, 0.55)]
def glass(a):
    rgb = a[..., :3]; h = np.zeros(rgb.shape[:2]); v = rgb.max(-1)
    for (i, j), _ in np.ndenumerate(h):
        h[i, j] = colorsys.rgb_to_hsv(*rgb[i, j])[0]
    # the cells were magenta/violet/blue/pink: spread their hues over five jewel colours, keep each pixel's brightness
    k = (np.floor(h * 360 / 9).astype(int) + np.floor(v * 7).astype(int) * 2) % len(JEWEL)
    pal = np.array(JEWEL)[k]
    out = pal * (0.35 + 1.1 * (v / max(v.max(), 1e-3)))[..., None]
    lead = (v < 0.12)[..., None]
    a = a.copy(); a[..., :3] = np.where(lead, rgb * 0.6, np.clip(out, 0, 1)); return a

def main(src, dst):
    os.makedirs(dst, exist_ok=True); done = []
    def put(n, a):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')
        open(os.path.join(dst, 'VM_%s.blp' % n), 'wb').write(T.blp(im)); im.convert('RGB').save(os.path.join(dst, 'VM_%s.png' % n)); done.append(n)
    for n in WALLS: put(n, walls(load(src, n), n in ALL_TIMBER))
    for n in WINDOWS: put(n, windows(load(src, n)))
    for n, r in ROOFS.items(): put(n, roof(load(src, n), load(src, r)))
    put(GLASS, glass(load(src, GLASS)))
    print('recoloured', len(done), done)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
