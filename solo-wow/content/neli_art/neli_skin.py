# Neli's skin, after her mother's: Lady Katrana Prestor's own baked texture (display 8769, BakedNpcTextures\30abbecf...blp)
# gives the tone and the fine shading of her skin. Every skin pixel of Neli's baked face and dress pages is re-toned to
# Katrana's (keeping Neli's own painted shading, blush, lips and lids relative to it) and takes on the grain of her skin.
import os
import numpy as np
from PIL import Image, ImageFilter
SKIN_SRC = '/home/claude/neli/export/skin/katrana_bake.png'
SKIN_GRAIN = 0.55                                       # how much of Katrana's skin grain to carry over (1 = all of it)
SKIN_MIX = float(os.environ.get('SKINMIX', '0.5'))       # how far toward her mother's tone (1 = the same; less keeps her paler)
_K = np.asarray(Image.open(SKIN_SRC).convert('RGB')).astype(np.float32)
_arm = _K[14:150, 4:124]; _f = _K[170:250, 0:60]
def _mean(a):
    a = a.reshape(-1, 3); m = (a[:, 0] - a[:, 2] > 15) & (a.sum(1) > 350); return a[m].mean(0)
K_TONE = 0.6 * _mean(_arm) + 0.4 * _mean(_f)            # her mother's skin colour (arms and face)
_in = _K[34:140, 8:120].mean(2)                         # inside the arm skin, clear of the trim
_hp = _in - np.asarray(Image.fromarray(_in.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
GRAIN_STD = float((_hp / _in.mean()).std())             # how strong her skin's fine mottling is, relative to its tone
def _grain(H, W, seed=8769):
    """a mottle with the strength of Katrana's skin detail, at the same fineness on Neli's pages (no repeating pattern)"""
    rng = np.random.default_rng(seed); n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    im = Image.fromarray(np.clip(n * 40 + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.0))
    g = np.asarray(im).astype(np.float32) - 128; return g / (g.std() + 1e-6) * GRAIN_STD
def skin_mask(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; s = r + g + b
    return (r >= g) & (g >= b - 4) & (r - b > 12) & (r - b < 95) & (s > 420)
def reskin(img, base=None):
    im = img.convert('RGBA'); a = np.asarray(im).astype(np.float32); rgb = a[..., :3]
    m = skin_mask(rgb)
    if not m.any(): return im
    N = base if base is not None else rgb[m].reshape(-1, 3).mean(0) if False else np.median(rgb[m].reshape(-1, 3), 0)
    T_ = N + (K_TONE - N) * SKIN_MIX                       # her tone: part way from her own pale one to her mother's
    out = rgb.copy(); out[m] = rgb[m] * (T_ / N)
    H, W = m.shape; g = _grain(H, W)
    out[m] *= (1 + SKIN_GRAIN * g[m])[:, None]
    # soften the mask's edge so re-toned skin meets the lines and painted features without a seam
    soft = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    edge = (soft > 0.02) & ~m[..., None]
    tone = rgb * (T_ / N)
    out = np.where(edge, rgb * (1 - soft) + tone * soft, out)
    a[..., :3] = np.clip(out, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')
