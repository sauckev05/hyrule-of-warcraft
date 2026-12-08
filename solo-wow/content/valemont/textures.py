"""The manor's textures: gothic-purple recolours of the building textures, and the hall's own (checker marble, stained glass,
gold, banner, plaques, fire, runner), written as BLP2 for World\\wmo\\Azeroth\\Buildings\\Valemont\\."""
import io, os, struct, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
EXT = '/mnt/user-data/uploads/New folder/_download/extract/'
OUT = '/tmp/wmo/vm_tex/'; os.makedirs(OUT, exist_ok=True)
MPQDIR = 'World\\wmo\\Azeroth\\Buildings\\Valemont\\'

def blp(img, alpha=None):
    """BLP2 DXT1 (opaque) or DXT3 (alpha), every mip level"""
    im = img.convert('RGBA')
    if alpha is None: alpha = np.asarray(im)[..., 3].min() < 250
    fmt = 'DXT3' if alpha else 'DXT1'; w, h = im.size; levels = []; lw, lh = w, h
    while True:
        lvl = im if (lw, lh) == (w, h) else im.resize((lw, lh), Image.LANCZOS)
        b = io.BytesIO(); lvl.save(b, 'DDS', pixel_format=fmt); levels.append(b.getvalue()[128:])
        if lw == 1 and lh == 1: break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
    levels = levels[:16]; pos = 20 + 64 + 64 + 1024; offs, sizes = [], []
    for d in levels: offs.append(pos); sizes.append(len(d)); pos += len(d)
    offs += [0] * (16 - len(offs)); sizes += [0] * (16 - len(sizes))
    out = bytearray(b'BLP2') + struct.pack('<I', 1) + struct.pack('<BBBB', 2, 8 if alpha else 0, 1 if alpha else 0, 1)
    out += struct.pack('<II', w, h) + struct.pack('<16I', *offs) + struct.pack('<16I', *sizes) + bytes(1024)
    for d in levels: out += d
    return bytes(out)

def src_path(tex):
    """the extracted copy of a DUNGEONS\\TEXTURES\\... texture, the patch.MPQ one first"""
    rel = tex.replace('\\', '/')
    for base in (EXT + 'patch/', EXT):
        for cand in (rel, rel.upper()):
            if os.path.exists(base + cand): return base + cand
    return None

# kind -> (brightness, tint, tint amount)
KIND = {'wall': (0.58, (0.63, 0.52, 0.78), 0.55), 'intwall': (0.52, (0.62, 0.46, 0.76), 0.55), 'roof': (0.60, (0.46, 0.15, 0.80), 0.85),
        'wood': (0.50, (0.55, 0.34, 0.62), 0.45), 'floor': (0.70, (0.60, 0.50, 0.72), 0.45), 'window': (1.05, (0.72, 0.36, 1.0), 0.85),
        'metal': (0.75, (0.6, 0.5, 0.7), 0.3), 'rug': (0.85, (0.55, 0.12, 0.70), 0.9), 'keep': None}
def kind_of(name):
    n = name.upper()
    if 'VINE' in n: return 'keep'
    if 'RUG' in n: return 'rug'
    if 'WND' in n or 'WINDOW' in n: return 'window'
    if 'ROOF' in n and 'WOODROOF' not in n: return 'roof'
    if any(k in n for k in ('COPPER', 'MINERAIL', 'WROUGHT', 'SPIRE', 'CLOCKFACE', 'METAL_FLOOR')): return 'metal'
    if any(k in n for k in ('SUPPORTS', 'WOODTRIM', 'WOODROOF', 'INT_TRIM', 'CEILING', 'WOOD_FLOOR', 'FURNITURE', 'GREENHOUSEWOOD', 'TRIM_02', 'DOORS')): return 'wood'
    if any(k in n for k in ('STREET', 'SIDEWALK', 'STONEFLOOR', 'INT_FLOOR')): return 'floor'
    if 'INT_WALL' in n: return 'intwall'
    return 'wall'

def recolor(img, kind):
    a = np.asarray(img.convert('RGBA')).astype(np.float32) / 255.0
    if KIND[kind] is None: return img.convert('RGBA')
    bright, tint, amt = KIND[kind]; rgb = a[..., :3]
    lum = (0.30 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2])[..., None]
    t = np.array(tint, np.float32); t = t / (0.30 * t[0] + 0.59 * t[1] + 0.11 * t[2])
    grey = np.repeat(lum, 3, -1); col = lum * t
    out = (grey * (1 - amt) + col * amt) * bright
    if kind == 'window':                          # the panes (bright, bluish) turn violet; the leading stays dark
        blue = np.clip((rgb[..., 2:3] - rgb[..., 0:1]) * 4 + lum - 0.3, 0, 1)
        out = out * (1 - blue) + np.array([0.62, 0.28, 0.95]) * (0.4 + lum) * blue
    a[..., :3] = np.clip(out, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8), 'RGBA')

def noise(h, w, scale, seed, octaves=4):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = max(2, int(scale * 2 ** o)); g = rng.random((n + 1, n + 1)).astype(np.float32); g[-1] = g[0]; g[:, -1] = g[:, 0]   # tiles
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + w // n, h + h // n), Image.BICUBIC)
        out += amp * np.asarray(im, np.float32)[:h, :w] / 255.0; tot += amp; amp *= 0.5
    return out / tot

def save(name, img, alpha=None):
    open(OUT + name + '.blp', 'wb').write(blp(img, alpha)); img.convert('RGBA').save(OUT + name + '.png')
    return MPQDIR + name + '.blp'

def marble(base, vein, seed, n=128):
    v = noise(n, n, 3, seed, 5); veins = np.abs(np.sin((v * 9 + noise(n, n, 2, seed + 1) * 4) * math.pi))
    veins = np.clip(1 - veins * 6, 0, 1) ** 2
    c = np.array(base, np.float32)[None, None] * (0.85 + 0.3 * noise(n, n, 6, seed + 2)[..., None])
    c = c * (1 - veins[..., None] * 0.8) + np.array(vein, np.float32)[None, None] * veins[..., None] * 0.8
    return np.clip(c, 0, 1)

def build_custom():
    paths = {}
    # checker marble: 2x2 tiles (one black, one purple each way), thin dark grout; the floor maps 8 yd per repeat
    n = 128; t = np.zeros((2 * n, 2 * n, 3), np.float32)
    blk = marble((0.06, 0.05, 0.07), (0.35, 0.30, 0.40), 3); pur = marble((0.36, 0.12, 0.50), (0.75, 0.6, 0.85), 5)
    t[:n, :n] = blk; t[n:, n:] = blk[::-1]; t[:n, n:] = pur; t[n:, :n] = pur[:, ::-1]
    for g in (0, n - 1, n, 2 * n - 1): t[g, :] *= 0.4; t[:, g] *= 0.4
    paths['checker'] = save('VM_CHECKER', Image.fromarray((t * 255).astype(np.uint8)))
    # gold: brushed, with soft highlights
    g = noise(64, 64, 4, 11); s = np.clip(0.75 + 0.35 * g, 0, 1.2)[..., None] * np.array([0.93, 0.72, 0.30])
    paths['gold'] = save('VM_GOLD', Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)))
    # runner: deep purple velvet with a faint diamond damask
    yy, xx = np.mgrid[0:128, 0:128] / 128.0; dm = (np.abs(((xx * 4) % 1) - 0.5) + np.abs(((yy * 4) % 1) - 0.5) < 0.22).astype(np.float32)
    r = (0.30 + 0.06 * dm + 0.05 * noise(128, 128, 8, 13))[..., None] * np.array([1.0, 0.25, 1.25])
    paths['runner'] = save('VM_RUNNER', Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8)))
    # soot black for the firebox, and the fire itself
    paths['black'] = save('VM_SOOT', Image.fromarray((np.clip(noise(64, 64, 6, 17) * 0.08, 0, 1)[..., None].repeat(3, -1) * 255).astype(np.uint8)))
    yy, xx = np.mgrid[0:128, 0:128] / 128.0; f = np.clip(0.1 + yy * 1.1 + (noise(128, 128, 5, 19) - 0.5) * 0.8, 0, 1)
    fire = np.stack([np.clip(f * 1.4, 0, 1), np.clip(f ** 1.6 * 1.1, 0, 1), np.clip(f ** 4 * 0.6, 0, 1)], -1)
    paths['fire'] = save('VM_FIRE', Image.fromarray((fire * 255).astype(np.uint8)))
    # stained glass: violet / indigo / magenta / blue cells in dark leading
    rng = np.random.default_rng(23); N = 256; pts = rng.random((60, 2)) * N
    pts = np.vstack([pts + np.array([dx, dy]) * N for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:N, 0:N]; P = np.stack([xx, yy], -1).reshape(-1, 1, 2).astype(np.float32)
    d = np.linalg.norm(P - pts[None], axis=2); o = np.sort(d, 1); idx = np.argmin(d, 1) % 60
    pal = np.array([(0.45, 0.10, 0.70), (0.70, 0.25, 0.95), (0.20, 0.12, 0.65), (0.85, 0.15, 0.50), (0.55, 0.35, 0.95), (0.30, 0.05, 0.45)])
    col = pal[rng.integers(0, len(pal), 60)][idx] * (0.8 + 0.4 * rng.random(60)[idx])[:, None]
    lead = (o[:, 1] - o[:, 0]) < 3.0; col[lead] = (0.05, 0.04, 0.06)
    paths['glass'] = save('VM_STAINEDGLASS', Image.fromarray((np.clip(col, 0, 1).reshape(N, N, 3) * 255).astype(np.uint8)))
    # the Valemont banner: purple cloth, gold border, a gold crescent over a star, swallowtail foot (cut out)
    W, H = 128, 256; im = Image.new('RGBA', (W, H)); px = np.zeros((H, W, 4), np.float32)
    cloth = (0.30 + 0.08 * noise(H, W, 6, 29))[..., None] * np.array([1.0, 0.22, 1.35]); px[..., :3] = np.clip(cloth, 0, 1); px[..., 3] = 1
    yy, xx = np.mgrid[0:H, 0:W]; cut = yy > H - 40 + np.abs(xx - W / 2) * (-40 / (W / 2)) + 0   # V-shaped notch at the foot
    notch = (yy > (H - 44) + (W / 2 - np.abs(xx - W / 2)) * (-0.0)) & (yy - (H - 44) > (44 - np.abs(xx - W / 2) * 44 / (W / 2)))
    px[..., 3] = np.where(notch, 0, 1)
    border = (xx < 7) | (xx > W - 8) | (yy < 7)
    px[border, :3] = (0.92, 0.72, 0.28)
    im = Image.fromarray((px * 255).astype(np.uint8), 'RGBA'); dr = ImageDraw.Draw(im)
    dr.ellipse((28, 58, 100, 130), fill=(236, 186, 72, 255)); dr.ellipse((44, 50, 112, 122), fill=tuple((cloth[90, 64] * 255).astype(int)) + (255,))
    star = [(64 + 16 * math.cos(math.pi / 2 + k * math.pi / 5) * (1 if k % 2 == 0 else 0.45), 160 - 16 * math.sin(math.pi / 2 + k * math.pi / 5) * (1 if k % 2 == 0 else 0.45)) for k in range(10)]
    dr.polygon(star, fill=(236, 186, 72, 255))
    paths['banner'] = save('VM_BANNER', im, alpha=True)
    # plaques: gold lettering on dark wood
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 58)
    except Exception: font = ImageFont.load_default()
    for slug, text in (('mainhouse', 'Main House'), ('neliswing', "Neli's Wing"), ('ladyvalemontstower', "Lady Valemont's Tower")):
        wood = (0.10 + 0.05 * noise(128, 512, 6, 31))[..., None] * np.array([1.0, 0.75, 0.9])
        im = Image.fromarray((np.clip(wood, 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        dr.rectangle((6, 6, 505, 121), outline=(226, 176, 70), width=5)
        sz = 58
        while True:
            f_ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', sz) if sz != 58 else font
            bb = dr.textbbox((0, 0), text, font=f_)
            if bb[2] - bb[0] < 470 or sz < 20: break
            sz -= 4
        dr.text((256 - (bb[2] - bb[0]) / 2 - bb[0], 64 - (bb[3] - bb[1]) / 2 - bb[1]), text, font=f_, fill=(236, 186, 72))
        paths['plaque_' + slug] = save('VM_PLAQUE_' + slug.upper(), im)
    return paths

def build_recolors(textures):
    """textures: source paths (DUNGEONS\\TEXTURES\\...) -> {source path: new MPQ path or the original when it cannot be recoloured}"""
    out = {}
    for t in textures:
        sp = src_path(t)
        if sp is None: out[t] = t; continue                       # not extracted (World\\... doodad textures): used as is
        k = kind_of(t.split('\\')[-1]); img = Image.open(sp)
        out[t] = save('VM_' + t.split('\\')[-1].rsplit('.', 1)[0].replace(' ', '_'), recolor(img, k))
    return out

if __name__ == '__main__':
    import sys; sys.path.insert(0, '/tmp/wmo'); import wmoread
    from sources import SRC
    allt = set()
    for k, p in SRC.items():
        r, gs = wmoread.read(p)
        for i in range(len(r['momt'])): allt.add(r['tex'](i))
    allt |= {'DUNGEONS\\TEXTURES\\DOOR\\MM_STRMWND_DOORS_01.BLP', 'DUNGEONS\\TEXTURES\\WALLS\\MM_STRMWND_WALL_01.BLP'}
    rc = build_recolors(sorted(allt)); cu = build_custom()
    import json; json.dump(dict(recolor=rc, custom=cu), open('/tmp/wmo/vm_tex/map.json', 'w'), indent=1)
    print(len(rc), 'recoloured/kept;', sum(v.startswith(MPQDIR) for v in rc.values()), 'new;', len(cu), 'custom')
