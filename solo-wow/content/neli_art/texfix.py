# Texture-only fixes on Neli's built model files (the art workspace that built them is gone): reads a patch-N.MPQ, and for
# every look's pages
#  - the lash rim's plain skin takes the face's own texel right under it and fades clear from 11.5 to 14.5 mm off the eye
#    centre (lash lines stay): no ring round her eyes at a distance;
#  - every page's gaps take their islands' colours (push-pull) and the mip levels are box averages of premultiplied colour:
#    no specks or lines bleeding in from neighbouring islands at a distance.
# usage: texfix.py <patch-N in> <patch-N out>
import sys, io, struct, os, numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpq, m2tool
def raster(pieces, W, H):
    pos = np.zeros((H, W, 3), np.float32); cov = np.zeros((H, W), bool)
    for co, tri, uv in pieces:
        P3 = co[tri]; U = uv[tri]; X = U[..., 0] * W - 0.5; Y = U[..., 1] * H - 0.5          # M2 uv: v down
        for k in range(len(tri)):
            x, y = X[k], Y[k]
            x0, x1 = max(0, int(np.floor(x.min()))), min(W - 1, int(np.ceil(x.max()))); y0, y1 = max(0, int(np.floor(y.min()))), min(H - 1, int(np.ceil(y.max())))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(d) < 1e-9: continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d; c = 1 - a - b
            ins = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
            if not ins.any(): continue
            p = a[..., None] * P3[k, 0] + b[..., None] * P3[k, 1] + c[..., None] * P3[k, 2]
            pos[gy[ins], gx[ins]] = p[ins]; cov[gy[ins], gx[ins]] = True
    return pos, cov
def soft_w(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; s = r + g + b
    def sm(a, b_, x): t = np.clip((x - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)
    return sm(-8, 0, r - g) * sm(-12, -4, g - b) * sm(4, 16, r - b) * sm(110, 92, r - b) * sm(200, 330, s)
def fill_gaps(a, valid):
    rgb = a[..., :3]; w = valid.astype(np.float32); levels = [(rgb * w[..., None], w)]
    while levels[-1][1].shape[0] > 1 and levels[-1][1].shape[1] > 1:
        c, ww = levels[-1]; H, W = ww.shape; c = c[:H // 2 * 2, :W // 2 * 2]; ww = ww[:H // 2 * 2, :W // 2 * 2]
        levels.append((c.reshape(H // 2, 2, W // 2, 2, 3).sum((1, 3)), ww.reshape(H // 2, 2, W // 2, 2).sum((1, 3))))
    col = levels[-1][0] / np.maximum(levels[-1][1], 1e-9)[..., None]
    for c, ww in reversed(levels[:-1]):
        H, W = ww.shape; up = np.repeat(np.repeat(col, 2, 0), 2, 1)
        up = np.pad(up, ((0, max(0, H - up.shape[0])), (0, max(0, W - up.shape[1])), (0, 0)), mode='edge')[:H, :W]
        own = c / np.maximum(ww, 1e-9)[..., None]; k = np.clip(ww, 0, 1)[..., None]; col = own * k + up * (1 - k)
    out = a.copy(); out[..., :3] = np.where(valid[..., None], rgb, col); return out
def blp_dxt(arr_, alpha):
    im = Image.fromarray(np.clip(arr_, 0, 255).astype(np.uint8), 'RGBA'); fmt = 'DXT3' if alpha else 'DXT1'
    w, h = im.size; levels = []; lw, lh = w, h; pm = arr_.astype(np.float32).copy()
    if alpha: pm[..., :3] *= pm[..., 3:4] / 255.0
    while True:
        if (lw, lh) == (w, h): lvl = im
        else:
            q = np.asarray(Image.fromarray(pm[..., 3]).resize((lw, lh), Image.BOX)).astype(np.float32)
            c = np.dstack([np.asarray(Image.fromarray(pm[..., k]).resize((lw, lh), Image.BOX)) for k in range(3)]).astype(np.float32)
            if alpha:
                cp = np.dstack([np.asarray(im.getchannel(k).resize((lw, lh), Image.BOX)) for k in 'RGB']).astype(np.float32)
                c = np.where(q[..., None] > 4.0, c * 255.0 / np.maximum(q[..., None], 1e-3), cp)
            lvl = Image.fromarray(np.dstack([np.clip(c, 0, 255), np.clip(q, 0, 255)]).astype(np.uint8), 'RGBA')
        bb = io.BytesIO(); lvl.save(bb, 'DDS', pixel_format=fmt); levels.append(bb.getvalue()[128:])
        if lw == 1 and lh == 1: break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
    levels = levels[:16]; p_ = 20 + 64 + 64 + 1024; offs, sizes = [], []
    for d in levels: offs.append(p_); sizes.append(len(d)); p_ += len(d)
    offs += [0] * (16 - len(offs)); sizes += [0] * (16 - len(sizes))
    out = bytearray(b'BLP2') + struct.pack('<I', 1) + struct.pack('<BBBB', 2, 8 if alpha else 0, 1 if alpha else 0, 1)
    out += struct.pack('<II', w, h) + struct.pack('<16I', *offs) + struct.pack('<16I', *sizes) + bytes(1024)
    for d in levels: out += d
    return bytes(out)
def sub_geo(m, s):
    V = m['V'][s['v0']:s['v0'] + s['vn']]; return np.array(V['p'], np.float64), np.array(s['I']).reshape(-1, 3), np.array(V['uv'], np.float64)
def fix_rim(a, m, face_tex):
    H_, W_ = a.shape[:2]
    fsubs = [s for s in m['subs'] if s['tex'] == face_tex]
    gface = [s for s in fsubs if s['blend'] == 0]; blends = [s for s in fsubs if s['blend'] >= 2]
    if not gface or not blends: return a
    rim = max(blends, key=lambda s: s['vn']); irises = [s for s in blends if s is not rim and 200 < s['vn'] < 300]
    if rim['vn'] < 400 or len(irises) != 2: print('  no rim found'); return a
    eye = {}
    for s in irises:
        c = sub_geo(m, s)[0].mean(0); eye[1 if c[1] > 0 else -1] = c
    fco, ftri, fuv = sub_geo(m, gface[0])
    from scipy.spatial import cKDTree
    # the face texel under a 3D point: nearest face triangle by its centroid, then barycentric (the face is coarse but flat-ish)
    cen = fco[ftri].mean(1); kt = cKDTree(cen)
    def face_at(P):
        _, kk = kt.query(P, k=4); out = np.zeros((len(P), 3))
        for i, p in enumerate(P):
            best = None
            for k in kk[i]:
                A_, B_, C_ = fco[ftri[k]]; n = np.cross(B_ - A_, C_ - A_); n /= np.linalg.norm(n) + 1e-12; q = p - n * ((p - A_) @ n)
                v0, v1, v2 = B_ - A_, C_ - A_, q - A_
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 or 1e-12
                w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
                bad = max(0, -w0) + max(0, -w1) + max(0, -w2)
                if best is None or bad < best[0]: best = (bad, k, np.clip([w0, w1, w2], 0, 1))
            _, k, ww = best; ww = ww / ww.sum(); u = (fuv[ftri[k]] * ww[:, None]).sum(0)
            fx = u[0] * W_ - 0.5; fy = u[1] * H_ - 0.5; x0 = int(np.clip(np.floor(fx), 0, W_ - 2)); y0 = int(np.clip(np.floor(fy), 0, H_ - 2))
            tx = np.clip(fx - x0, 0, 1); ty = np.clip(fy - y0, 0, 1); q4 = face0[y0:y0 + 2, x0:x0 + 2, :3]
            out[i] = (q4[0, 0] * (1 - tx) + q4[0, 1] * tx) * (1 - ty) + (q4[1, 0] * (1 - tx) + q4[1, 1] * tx) * ty
        return out
    face0 = a.copy()
    pos, cov = raster([sub_geo(m, rim)], W_, H_); ys, xs = np.where(cov); rgb = a[ys, xs, :3]; P = pos[ys, xs].astype(np.float64)
    ws = soft_w(rgb); base = np.median(rgb[ws > 0.8], 0)
    close = np.clip(1 - np.abs(rgb - base).max(1) / 60.0, 0, 1); f = np.clip(rgb / base, 0, 1.08)
    fs = face_at(P); fsw = soft_w(fs)
    want = np.where((fsw > 0.8)[:, None], fs, base) * f
    w = (ws * close)[:, None]; a[ys, xs, :3] = rgb * (1 - w) + want * w
    ec = np.where((P[:, 1] > 0)[:, None], eye[1], eye[-1]); dd = np.linalg.norm((P - ec)[:, 1:], axis=1)
    keep = np.clip((0.0145 - dd) / 0.003, 0, 1); lash = (f.min(1) < 0.55) & (dd < 0.0165)
    a[ys, xs, 3] = a[ys, xs, 3] * np.where(lash, 1.0, keep)
    print('  rim: %d texels, eyes at %s / %s' % (len(ys), eye[1].round(4), eye[-1].round(4)))
    return a
def fix_look(files, m2name):
    m = m2tool.load_bytes(files[m2name]) if hasattr(m2tool, 'load_bytes') else None
    return m
def fix_normals(m, data):
    """the pieces laid on her face (lash rim, lids, brows, flush) take the normals the face itself is lit with at the spot
    under each of their vertices (its triangle's own vertex normals, interpolated), so the game lights them exactly alike"""
    b = bytearray(data); V = m['V']; subs = m['subs']
    face = [s for s in subs if s['tex'].lower().endswith('_face.blp') and s['blend'] == 0]
    if not face: return data
    fs = face[0]; fco = np.array(V['p'][fs['v0']:fs['v0'] + fs['vn']], np.float64); fn = np.array(V['n'][fs['v0']:fs['v0'] + fs['vn']], np.float64)
    ftri = np.array(fs['I']).reshape(-1, 3); from scipy.spatial import cKDTree; kt = cKDTree(fco[ftri].mean(1)); n_done = 0
    over = [s for s in subs if s is not fs and (s['tex'].lower().endswith('_face.blp') or 'brow' in s['tex'].lower() or 'blush' in s['tex'].lower())]
    over = [s for s in over if not (s['blend'] >= 2 and 200 < s['vn'] < 300 and s['tex'].lower().endswith('_face.blp'))]   # not the irises
    for s in over:
        P = np.array(V['p'][s['v0']:s['v0'] + s['vn']], np.float64)
        _, kk = kt.query(P, k=6)
        for i, p in enumerate(P):
            best = None
            for k in kk[i]:
                A_, B_, C_ = fco[ftri[k]]; n = np.cross(B_ - A_, C_ - A_); n /= np.linalg.norm(n) + 1e-12; q = p - n * ((p - A_) @ n)
                v0, v1, v2 = B_ - A_, C_ - A_, q - A_
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 or 1e-12
                w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
                bad = max(0, -w0) + max(0, -w1) + max(0, -w2) + abs((p - A_) @ n) * 10
                if best is None or bad < best[0]: best = (bad, k, np.clip([w0, w1, w2], 0, 1))
            _, k, ww = best; ww = ww / ww.sum(); nn = (fn[ftri[k]] * ww[:, None]).sum(0); nn /= np.linalg.norm(nn) + 1e-12
            struct.pack_into('<3f', b, m['vofs'] + (s['v0'] + i) * 48 + 20, *nn); n_done += 1
    print('  normals from the face for', n_done, 'vertices of', len(over), 'pieces')
    return bytes(b)
def main(src, dst):
    arc = mpq.Archive(src); names = [n for n in arc.read('(listfile)').decode().split('\r\n') if n]; files = {n: arc.read(n) for n in names}
    tmp = '/tmp/texfix_m2'; os.makedirs(tmp, exist_ok=True)
    users = {}                                      # texture -> [(model, sub)]
    models = {}
    for n in names:
        if n.lower().endswith('.m2'):
            p = os.path.join(tmp, n.split('\\')[-1]); open(p, 'wb').write(files[n]); models[n] = m2tool.load(p)
            files[n] = fix_normals(models[n], files[n]); print(n)
            for s in models[n]['subs']: users.setdefault(s['tex'].lower(), []).append((n, s))
    for n in names:
        if not n.lower().endswith('.blp'): continue
        b = files[n]; alpha = b[9] != 0
        if 'blush' in n.lower() or 'glow' in n.lower(): continue   # the flush's colour ramp and the lantern's glow: left as they are
        a = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')).astype(np.float32); H_, W_ = a.shape[:2]
        us = users.get(n.lower(), [])
        if 'face' in n.lower() and us: a = fix_rim(a, models[us[0][0]], us[0][1]['tex'])
        if us and W_ >= 64:
            cov = np.zeros((H_, W_), bool)
            for mn, s in us: cov |= raster([sub_geo(models[mn], s)], W_, H_)[1]
            if cov.mean() < 0.005: print(n, 'left as it is: its pieces cover almost none of the page'); continue
            grow = np.asarray(Image.fromarray((cov * 255).astype(np.uint8)).filter(__import__('PIL.ImageFilter', fromlist=['x']).MaxFilter(5))) > 0
            a = fill_gaps(a, grow)
        files[n] = blp_dxt(a, alpha); print(n, W_, H_, 'alpha' if alpha else 'opaque', len(us), 'batches')
    mpq.write_archive(dst, files); print('WROTE', dst, len(files))
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
