"""The manor's passage doors: a copy of MonestaryBossDoor.m2 (its Open/Close animations) wearing its own texture - the
manor's recoloured timber, lighter, vertical planks in the panels and a slightly darker frame, no stud/boss in the middle -
and a GameObjectDisplayInfo row for it (7901, copied from 443's sounds) in the client's DBC (patch-V) and the server's.
python3 build_passage_door.py <installed patch-V dir (World/..., DBFilesClient/)> <out dir>
Writes <out>/World/Generic/Valemont/ValemontPassageDoor.m2 + .blp, <out>/DBFilesClient/GameObjectDisplayInfo.dbc, a preview."""
import os, sys, struct, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import m2x, textures
DISPLAY = 7901; SRC_DISPLAY = 443
MODEL = 'World\\Generic\\Valemont\\ValemontPassageDoor'
WOOD = np.array([0.40, 0.31, 0.24]) * 1.38       # the walls' timber (recolor_exterior.WOOD), lighter
N = 512

def model():
    b = bytearray(m2x.mpq.read_chain(m2x.ARCS, m2x.find('MonestaryBossDoor')))
    nt, ot = struct.unpack_from('<II', b, 0x5C)
    name = (MODEL + '.blp').upper().encode() + b'\0'
    while len(b) % 16: b.append(0)
    off = len(b); b += name
    t, f, ln, no = struct.unpack_from('<IIII', b, ot)
    assert b'MONASTERYDOOR01.BLP' in bytes(b[no:no + ln]).upper(), bytes(b[no:no + ln])
    struct.pack_into('<IIII', b, ot, t, f, len(name), off)
    return bytes(b)

def dbc_add(raw):
    n, f, rs, ss = struct.unpack_from('<4I', raw, 4)
    rows = [bytearray(raw[20 + i * rs:20 + (i + 1) * rs]) for i in range(n)]; st = bytearray(raw[20 + n * rs:])
    ids = [struct.unpack_from('<I', r)[0] for r in rows]
    rows = [r for r, i in zip(rows, ids) if i != DISPLAY]
    src = next(r for r, i in zip(rows, ids) if i == SRC_DISPLAY)
    new = bytearray(src); so = len(st); st += (MODEL + '.mdx').encode() + b'\0'
    struct.pack_into('<II', new, 0, DISPLAY, so); rows.append(new)
    return b'WDBC' + struct.pack('<4I', len(rows), f, rs, len(st)) + b''.join(rows) + bytes(st)

def _vnoise(x, y, seed):
    """smooth value noise on a 64-periodic lattice"""
    rng = np.random.default_rng(seed); g = rng.random((64, 64)).astype(np.float32)
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = g[yi % 64, xi % 64]; b = g[yi % 64, (xi + 1) % 64]; c = g[(yi + 1) % 64, xi % 64]; d = g[(yi + 1) % 64, (xi + 1) % 64]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def wood(across, along, seed=0):
    """brightness of wood grain (about 1.0): fine streaks along the board, slow waviness, a few darker bands"""
    warp = _vnoise(across * 1.5, along * 0.35, seed + 1) * 1.2
    streak = 0.5 + 0.5 * np.sin((across * 9.0 + warp) * 2 * np.pi)
    fine = _vnoise(across * 40, along * 1.5, seed + 2)
    band = _vnoise(across * 3, along * 0.2, seed + 3)
    return 0.80 + 0.12 * streak + 0.10 * fine + 0.10 * band

def paint(tex_dir):
    d = np.load(os.path.join(HERE, 'data', 'monastery_door.npz')); V, UV, F, Nn = d['V'], d['UV'], d['F'], d['N']
    img = np.zeros((N, N, 3), np.float32); have = np.zeros((N, N), bool)
    xs = V[:, 0]; xmax = xs.max()
    # face order: back faces first so the carved front wins where the UV islands overlap
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); front = fn[:, 0] > 0
    order = list(np.where(~front)[0]) + list(np.where(front)[0])
    yy, xx = np.mgrid[0:N, 0:N]; px = (xx + 0.5) / N; py = (yy + 0.5) / N
    for i in order:
        t = F[i]; uv = UV[t]; p = V[t]
        x0, x1 = int(max(0, np.floor(uv[:, 0].min() * N) - 1)), int(min(N, np.ceil(uv[:, 0].max() * N) + 1))
        y0, y1 = int(max(0, np.floor(uv[:, 1].min() * N) - 1)), int(min(N, np.ceil(uv[:, 1].max() * N) + 1))
        if x1 <= x0 or y1 <= y0: continue
        X = px[y0:y1, x0:x1]; Y = py[y0:y1, x0:x1]
        a, b, c = uv; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den; l3 = 1 - l1 - l2
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not ins.any(): continue
        P3 = l1[..., None] * p[0] + l2[..., None] * p[1] + l3[..., None] * p[2]      # the point on the door (x depth, y across, z up)
        yd, zd = np.abs(P3[..., 1]), P3[..., 2]
        frame = front[i] and (p[:, 0].mean() > xmax - 0.06)                         # the raised frame: stiles, rails, the cross
        if frame:
            # frame boards: grain along the board (rails horizontal, stiles vertical), a touch darker
            horiz = (np.ptp(p[:, 2]) < np.ptp(p[:, 1]))
            g = wood(zd if horiz else yd, yd if horiz else zd, seed=7)
            tone = 0.84
        else:
            plank = 0.95; k = np.floor(yd / plank)
            g = wood(yd + k * 3.7, zd + k * 5.1, seed=11); tone = 1.0 + 0.05 * np.sin(k * 2.3)
            seam = np.minimum((yd % plank), plank - (yd % plank)) < 0.04
        col = WOOD[None, None] * (tone * g)[..., None]
        if not frame: col = np.where(seam[..., None], col * 0.55, col)
        if not front[i]: col = WOOD[None, None] * 0.8 * wood(yd, zd, seed=3)[..., None]
        sub = img[y0:y1, x0:x1]; hv = have[y0:y1, x0:x1]
        sub[ins] = col[ins]; hv[ins] = True
    # fill what no face covers (mip bleeding) with the nearest painted texel
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(~have, return_distances=False, return_indices=True)
    img = img[idx[0], idx[1]]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGB')

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    vd = os.path.join(out, 'World', 'Generic', 'Valemont'); os.makedirs(vd, exist_ok=True)
    tex_dir = os.path.join(src, 'World', 'wmo', 'Azeroth', 'Buildings', 'Valemont')
    im = paint(tex_dir); im.save(os.path.join(vd, 'ValemontPassageDoor.png'))
    open(os.path.join(vd, 'ValemontPassageDoor.blp'), 'wb').write(textures.blp(im, alpha=False))
    open(os.path.join(vd, 'ValemontPassageDoor.m2'), 'wb').write(model())
    os.makedirs(os.path.join(out, 'DBFilesClient'), exist_ok=True)
    raw = open(os.path.join(src, 'DBFilesClient', 'GameObjectDisplayInfo.dbc'), 'rb').read()
    open(os.path.join(out, 'DBFilesClient', 'GameObjectDisplayInfo.dbc'), 'wb').write(dbc_add(raw))
    print('passage door: display %d, model %s.m2' % (DISPLAY, MODEL))
