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

# ---- in the game: the grain follows her body, not the texture page ----
# The pages are cut into many islands at different scales and turns, so a page-space mottle breaks at every island edge
# (seams across her cheeks, round her eyes and on her chest). Instead every texel finds where on her body it sits
# (a position map rasterised from the pieces' UVs) and the mottle is a smooth 3D noise there: it runs on across seams.
# The tone change is soft by colour (no hard mask edges), and one base tone per look keeps the face and chest pages alike.
def raster(pieces, W, H):
    """pieces: [(co, tri, lv, uv)] -> position map (H, W, 3), coverage (H, W)"""
    pos = np.zeros((H, W, 3), np.float32); cov = np.zeros((H, W), bool)
    for co, tri, lv, uv in pieces:
        P3 = co[lv[tri]]; U = uv[tri]                                  # (n, 3, 3), (n, 3, 2)
        X = U[..., 0] * W - 0.5; Y = (1 - U[..., 1]) * H - 0.5
        for k in range(len(tri)):
            x, y = X[k], Y[k]
            x0, x1 = max(0, int(np.floor(x.min()))), min(W - 1, int(np.ceil(x.max()))); y0, y1 = max(0, int(np.floor(y.min()))), min(H - 1, int(np.ceil(y.max())))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(d) < 1e-9: continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
            c = 1 - a - b; ins = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
            if not ins.any(): continue
            p = a[..., None] * P3[k, 0] + b[..., None] * P3[k, 1] + c[..., None] * P3[k, 2]
            yy, xx = gy[ins], gx[ins]; pos[yy, xx] = p[ins]; cov[yy, xx] = True
    return pos, cov
def _hash(ix, iy, iz):
    h = np.sin(ix * 12.9898 + iy * 78.233 + iz * 37.719) * 43758.5453
    return h - np.floor(h)
def _vnoise(p, h):
    q = p / h; i = np.floor(q); f = q - i; f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return out - 0.5
def grain3d(pos, cov, h):
    """a mottle with the strength of Katrana's skin detail, smooth in 3D (features about h across)"""
    g = np.zeros(cov.shape, np.float32); p = pos[cov].astype(np.float64)
    v = _vnoise(p, h) + 0.5 * _vnoise(p + 7.31, h * 0.5)
    g[cov] = (v / (v.std() + 1e-9)) * GRAIN_STD
    return g
def soft_w(rgb):
    """how much a texel is skin, softly: warm, not too saturated, not dark (lash lines, fabric) - no hard edges"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; s = r + g + b
    sm = lambda a, b_, x: np.clip((x - a) / (b_ - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b_ - a), 0, 1))
    return sm(-8, 0, r - g) * sm(-12, -4, g - b) * sm(4, 16, r - b) * sm(110, 92, r - b) * sm(200, 330, s), sm(380, 440, s)
def base_tone(img):
    rgb = np.asarray(img.convert('RGB')).astype(np.float32); m = skin_mask(rgb)
    return np.median(rgb[m].reshape(-1, 3), 0)
def reskin3d(img, pos, cov, N, h):
    im = img.convert('RGBA'); a = np.asarray(im).astype(np.float32); rgb = a[..., :3]
    wt, wb = soft_w(rgb)
    T_ = N + (K_TONE - N) * SKIN_MIX; k = (T_ / N)
    g = grain3d(pos, cov, h)
    out = rgb * (1 + wt[..., None] * (k - 1)) * (1 + SKIN_GRAIN * (wt * wb * g))[..., None]
    a[..., :3] = np.clip(out, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')
def fill_gaps(img, valid):
    """push-pull: every texel outside the islands takes the colour of the nearest island, so no mip level
    blends the page's black background into her skin or cloth (alpha untouched)"""
    a = np.asarray(img.convert('RGBA')).astype(np.float32); rgb = a[..., :3]; w = valid.astype(np.float32)
    levels = [(rgb * w[..., None], w)]
    while levels[-1][1].shape[0] > 1:
        c, ww = levels[-1]; H, W = ww.shape
        c = c[:H // 2 * 2, :W // 2 * 2]; ww = ww[:H // 2 * 2, :W // 2 * 2]
        c2 = c.reshape(H // 2, 2, W // 2, 2, 3).sum((1, 3)); w2 = ww.reshape(H // 2, 2, W // 2, 2).sum((1, 3))
        levels.append((c2, w2))
    col = levels[-1][0] / np.maximum(levels[-1][1], 1e-9)[..., None]
    for c, ww in reversed(levels[:-1]):
        H, W = ww.shape
        up = np.repeat(np.repeat(col, 2, 0), 2, 1)[:H, :W]
        own = c / np.maximum(ww, 1e-9)[..., None]; k = np.clip(ww, 0, 1)[..., None]
        col = own * k + up * (1 - k)
    out = a.copy(); keep = valid[..., None]
    out[..., :3] = np.where(keep, rgb, col)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
