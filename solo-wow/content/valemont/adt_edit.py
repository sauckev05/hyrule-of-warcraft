"""Put Valemont Manor on the map: per ADT tile, flatten the island (MCVT + MCNR), drop the old doodads standing on it, add
the manor WMO (MWMO/MWID/MODF) and its doodads (MMDX/MMID/MDDF), and rebuild every chunk's MCRF. Also rewrites the server's
height tiles (maps/000GXGY.map) the same way, with the floors of the hall and the buildings' ground floors on top."""
import sys, os, json, math, struct, numpy as np
from scipy import ndimage
T = 533.3333333; C = 32 * T; UNIT = T / 128
M = json.load(open('/tmp/wmo/out/manor.json')); CX, CY = M['origin'][:2]; PL = M['plateau']; GARDEN = M['garden']; POND_R = M['pond_r']
I = np.load('/tmp/island.npz'); big = I['big']
BLEND = np.clip((ndimage.distance_transform_edt(big) - 1) / 5.0, 0, 1) * big
GONE = ndimage.binary_dilation(big, iterations=3)          # old doodads standing here are cleared
UID_MANOR = 0x56A10000

def grid_rc(X, Y): return (-np.asarray(X) / T - 16) * 128, (-np.asarray(Y) / T - 1) * 128
def sample(A, X, Y, order=1):
    r, c = grid_rc(X, Y); return ndimage.map_coordinates(A.astype(np.float32), [np.atleast_1d(r), np.atleast_1d(c)], order=order, mode='constant', cval=0.0)
def new_height(X, Y, h0):
    b = sample(BLEND, X, Y); d = np.hypot(np.asarray(X) - CX - GARDEN[0], np.asarray(Y) - CY - GARDEN[1])
    pond = 3.0 * np.clip((POND_R + 2 - d) / 4, 0, 1) * (d < POND_R + 2)
    return np.asarray(h0) * (1 - b) + PL * b - pond * (b > 0.5)

# ---------------- the manor's own floors (for the server's height map) ----------------
def manor_ground_floors():
    sys.path.insert(0, '/tmp/wmo'); import wmoread, glob
    tris = []
    for f in sorted(glob.glob('/tmp/wmo/out/World/wmo/Azeroth/Buildings/Valemont/ValemontManor_*.wmo')):
        gb = open(f, 'rb').read()
        for tag, p in wmoread.chunks(gb):
            if tag != 'MOGP': continue
            g = {t2: q for t2, q in wmoread.chunks(p, 0x44)}
            if 'MOVT' not in g: continue
            V = np.frombuffer(g['MOVT'], '<f4').reshape(-1, 3); Fi = np.frombuffer(g['MOVI'], '<u2').reshape(-1, 3).astype(int); Py = np.frombuffer(g['MOPY'], 'u1').reshape(-1, 2)
            P = V[Fi]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nz = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9)
            walk = (nz > 0.7) & ((Py[:, 0] & 0x04) == 0) & (P[:, :, 2].mean(1) < PL + 3)    # collidable floors at ground level
            tris.append(P[walk])
    P = np.vstack(tris); P = P + np.array([CX, CY, 0]); return P
def ground_cover():
    """the manor's up-facing faces: at ground level (floors that cover the ground), below it (cellars and basements), and the
    stair steps that run down through ground level. A terrain block becomes a hole only where stairs go down and the
    manor covers all of it, so the stairs are not blocked by the ground and nothing opens to the outside."""
    sys.path.insert(0, '/tmp/wmo'); import wmoread, glob
    allup = []; steps = []; global GROUND, GROUNDT, WALLTREE, ROOFT; GROUND = []; WALLPTS = []; ROOFS = []
    for gi, f in enumerate(sorted(glob.glob('/tmp/wmo/out/World/wmo/Azeroth/Buildings/Valemont/ValemontManor_*.wmo'))):
        for tag, p in wmoread.chunks(open(f, 'rb').read()):
            if tag != 'MOGP': continue
            g = {t2: q for t2, q in wmoread.chunks(p, 0x44)}
            if 'MOVT' not in g or 'MLIQ' in g: continue
            V = np.frombuffer(g['MOVT'], '<f4').reshape(-1, 3); Fi = np.frombuffer(g['MOVI'], '<u2').reshape(-1, 3).astype(int)
            P = V[Fi]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nz = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9); z = P[:, :, 2].mean(1)
            up = nz > 0.5
            for tri in P[np.abs(nz) < 0.3]:                  # wall lines at knee height: inside a wall counts as covered
                cut = PL + 1.0; pts_ = []
                for a_, b_ in ((0, 1), (1, 2), (2, 0)):
                    za, zb = tri[a_, 2], tri[b_, 2]
                    if (za - cut) * (zb - cut) < 0: t_ = (cut - za) / (zb - za); pts_.append(tri[a_, :2] + t_ * (tri[b_, :2] - tri[a_, :2]))
                if len(pts_) == 2:
                    L_ = np.linalg.norm(pts_[1] - pts_[0]); k_ = max(2, int(L_ / 0.25) + 1)
                    WALLPTS.extend(list(np.linspace(pts_[0], pts_[1], k_)))
            ROOFS.append(P[(nz < -0.3) & (z > PL + 2)]); ROOFS.append(P[up & (z > PL + 2)]); allup.append(P[up & (z > PL - 12) & (z < PL + 1.5)]); GROUND.append(P[up & (z > PL - 0.6) & (z < PL + 1.5)])
            if M['groups'][gi] in ('GHB', 'GHA'): steps.append(P[up & (z > PL - 6.0) & (z < PL - 0.6)])
    from scipy.spatial import cKDTree; WALLTREE = cKDTree(np.array(WALLPTS) + np.array([CX, CY]))
    off = np.array([CX, CY, 0]); GROUNDT = np.vstack(GROUND) + off; ROOFT = np.vstack(ROOFS) + off; return np.vstack(allup) + off, np.vstack(steps) + off
COVER = None; STEPS = None
def covered(X, Y):
    return floor_height_at(COVER, X, Y) is not None
def near_steps(X0, Y0, X1, Y1):
    c = STEPS[:, :, :2].mean(1); return bool(((c[:, 0] > min(X0, X1) - 1) & (c[:, 0] < max(X0, X1) + 1) & (c[:, 1] > min(Y0, Y1) - 1) & (c[:, 1] < max(Y0, Y1) + 1)).any())
def floor_height_at(TR, X, Y):
    a, b, c = TR[:, 0], TR[:, 1], TR[:, 2]; v0 = b[:, :2] - a[:, :2]; v1 = c[:, :2] - a[:, :2]; v2 = np.array([X, Y]) - a[:, :2]
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den; v = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
    ok = (u >= -1e-3) & (v >= -1e-3) & (u + v <= 1 + 1e-3); z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2])
    return float(z[ok].max()) if ok.any() else None

# ---------------- ADT ----------------
def chunks(b, off=0, end=None):
    end = len(b) if end is None else end; out = []
    while off + 8 <= end:
        tag = b[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', b, off + 4)[0]
        if tag == 'MCNK' or True: out.append((tag, bytearray(b[off + 8:off + 8 + n]))); off += 8 + n
    return out
def strblob_list(blob):
    out = []; i = 0
    while i < len(blob):
        j = blob.find(b'\0', i)
        if j < 0: break
        out.append((i, blob[i:j].decode('latin1'))); i = j + 1
    return out
def chunk_bytes(tag, payload): return tag[::-1].encode() + struct.pack('<I', len(payload)) + bytes(payload)
def adt_pos(X, Y, Z): return (C - Y, Z, C - X)

def edit_adt(src, dst, tx, ty, doodads):
    b = open(src, 'rb').read(); top = chunks(b)
    get = lambda t: next(p for tg, p in top if tg == t)
    mmdx = get('MMDX'); mmid = list(struct.unpack('<%dI' % (len(get('MMID')) // 4), get('MMID')))
    mwmo = get('MWMO'); mwid = list(struct.unpack('<%dI' % (len(get('MWID')) // 4), get('MWID')))
    mddf = get('MDDF'); modf = get('MODF')
    D = [list(struct.unpack_from('<II3f3fHH', mddf, i * 36)) for i in range(len(mddf) // 36)]
    W = [bytearray(modf[i * 64:(i + 1) * 64]) for i in range(len(modf) // 64)]
    names = {o: s for o, s in strblob_list(mmdx)}
    # --- clear the old doodads on the island ---
    keepD = []
    for d in D:
        X, Y = C - d[4], C - d[2]; r, c = grid_rc(X, Y); ri, ci = int(round(float(r))), int(round(float(c)))
        inside = 0 <= ri < 384 and 0 <= ci < 384 and GONE[ri, ci]
        keepD.append(not inside)
    keepW = []
    for w_ in W:
        px, py, pz = struct.unpack_from('<3f', w_, 8); X, Y = C - pz, C - px; r, c = grid_rc(X, Y); ri, ci = int(round(float(r))), int(round(float(c)))
        keepW.append(not (0 <= ri < 384 and 0 <= ci < 384 and big[ri, ci]))
    oldD = {i: k for k, i in enumerate([i for i in range(len(D)) if keepD[i]])}; oldW = {i: k for k, i in enumerate([i for i in range(len(W)) if keepW[i]])}
    D2 = [D[i] for i in range(len(D)) if keepD[i]]; W2 = [W[i] for i in range(len(W)) if keepW[i]]
    print('  cleared %d doodads, %d WMOs from the island' % (len(D) - len(D2), len(W) - len(W2)))
    # --- the manor's doodads in this tile ---
    Xtop, Ytop = (32 - ty) * T, (32 - tx) * T
    def name_index(path):
        nonlocal mmdx
        mdx = path.rsplit('.', 1)[0] + '.MDX'
        for k, o in enumerate(mmid):
            if names.get(o, '').lower() == mdx.lower(): return k
        o = len(mmdx); mmdx += mdx.encode('latin1') + b'\0'; names[o] = mdx; mmid.append(o); return len(mmid) - 1
    newD = []
    for gi, d in enumerate(doodads):
        X, Y, Z = CX + d['pos'][0], CY + d['pos'][1], d['pos'][2]
        if not (Xtop - T < X <= Xtop and Ytop - T < Y <= Ytop): continue
        ax, ay, az = adt_pos(X, Y, Z)
        D2.append([name_index(d['path']), UID_MANOR + 1 + gi, ax, ay, az, 0.0, (math.degrees(d['yaw']) + 180.0) % 360.0, 0.0, max(1, int(round(d['scale'] * 1024))), 0]); newD.append(len(D2) - 1)
    # --- the manor WMO itself, in every tile it overlaps ---
    lo, hi = np.array(M['bbox'][0]), np.array(M['bbox'][1]); WXlo, WXhi = CX + lo[0], CX + hi[0]; WYlo, WYhi = CY + lo[1], CY + hi[1]
    manorW = None
    if WXlo < Xtop and WXhi > Xtop - T and WYlo < Ytop and WYhi > Ytop - T:
        root = M['root'].encode('latin1') + b'\0'; o = len(mwmo); mwmo += root; mwid.append(o)
        corners = [adt_pos(x, y, z) for x in (WXlo, WXhi) for y in (WYlo, WYhi) for z in (lo[2], hi[2])]; cmin = np.min(corners, 0); cmax = np.max(corners, 0)
        W2.append(bytearray(struct.pack('<II3f3f3f3fHHHH', len(mwid) - 1, UID_MANOR, *adt_pos(CX, CY, 0.0), 0.0, 180.0, 0.0, *cmin, *cmax, 0, 0, 0, 0))); manorW = len(W2) - 1
    # --- chunks: heights, normals, refs ---
    out_mcnk = []; nchanged = 0
    for tg, p in top:
        if tg != 'MCNK': continue
        blob = bytearray(chunk_bytes('MCNK', p))      # offsets count from the MCNK magic
        H = 8
        u32 = lambda o: struct.unpack_from('<I', blob, H + o)[0]
        wx, wy, wz = struct.unpack_from('<3f', blob, H + 0x68)
        ofsH = u32(0x14); hoff = ofsH + 8 if blob[ofsH:ofsH + 4] == b'TVCM' else ofsH + H + 8
        hv = np.array(struct.unpack_from('<145f', blob, hoff))
        XS = []; YS = []
        for row in range(9):
            for col in range(9): XS.append(wx - row * UNIT); YS.append(wy - col * UNIT)
            if row < 8:
                for col in range(8): XS.append(wx - (row + 0.5) * UNIT); YS.append(wy - (col + 0.5) * UNIT)
        XS = np.array(XS); YS = np.array(YS); h0 = wz + hv; hn = new_height(XS, YS, h0)
        changed = np.abs(hn - h0).max() > 0.01
        if changed:
            nchanged += 1; struct.pack_into('<145f', blob, hoff, *(hn - wz))
            # normals from the new heights: the 9x9 outer grid by differences, the inner points from their four corners
            G = np.array([hn[r_ * 17 + c_] for r_ in range(9) for c_ in range(9)]).reshape(9, 9)
            gX = np.zeros_like(G); gY = np.zeros_like(G)
            gX[1:-1] = (G[:-2] - G[2:]) / (2 * UNIT); gX[0] = (G[0] - G[1]) / UNIT; gX[-1] = (G[-2] - G[-1]) / UNIT       # d h / d X (rows step -X)
            gY[:, 1:-1] = (G[:, :-2] - G[:, 2:]) / (2 * UNIT); gY[:, 0] = (G[:, 0] - G[:, 1]) / UNIT; gY[:, -1] = (G[:, -2] - G[:, -1]) / UNIT
            NN = []
            for row in range(9):
                for col in range(9): NN.append((-gX[row, col], -gY[row, col], 1.0))
                if row < 8:
                    for col in range(8):
                        NN.append((-(gX[row:row + 2, col:col + 2].mean()), -(gY[row:row + 2, col:col + 2].mean()), 1.0))
            NN = np.array(NN); NN /= np.linalg.norm(NN, axis=1, keepdims=True)
            ofsN = u32(0x18); noff = ofsN + 8 if blob[ofsN:ofsN + 4] == b'RNCM' else ofsN + H + 8
            blob[noff:noff + 435] = np.clip(np.round(NN * 127), -127, 127).astype(np.int8).tobytes()
        # holes: a 2x2-cell block goes when the manor's ground floors cover all of it
        holes = struct.unpack_from('<H', blob, H + 0x3C)[0]; nh = 0
        if abs(wx - CX) < 250 and abs(wy - CY) < 250:
            for br in range(4):
                for bc in range(4):
                    pts = [(wx - (2 * br + a / 3) * UNIT, wy - (2 * bc + b2 / 3) * UNIT) for a in range(7) for b2 in range(7)]
                    X0, Y0 = wx - 2 * br * UNIT, wy - 2 * bc * UNIT
                    if not near_steps(X0, Y0, X0 - 2 * UNIT, Y0 - 2 * UNIT): continue
                    if np.mean([covered(X, Y) for X, Y in pts]) < 0.7: continue
                    # every point must be under a ground-level floor, over the stairs, or outside the building (paved below);
                    # a point with only a basement floor far below would open a pit to the sky
                    def ok(X, Y):
                        if floor_height_at(GROUNDT, X, Y) is not None or floor_height_at(STEPS, X, Y) is not None: return True
                        if WALLTREE.query([X, Y])[0] < 1.0: return True
                        if floor_height_at(ROOFT, X, Y) is not None: return True          # indoors: a ceiling or roof overhead
                        return not covered(X, Y)
                    if not all(ok(X, Y) for X, Y in pts): continue
                    holes |= 1 << (br * 4 + bc); nh += 1
                    cs = 2 * UNIT / 16                                 # what the building does not cover gets paving, at ground height
                    for a in range(16):
                        for b2 in range(16):
                            X, Y = X0 - (a + 0.5) * cs, Y0 - (b2 + 0.5) * cs
                            if not covered(X, Y): PATCHES.append([X0 - a * cs - CX, Y0 - b2 * cs - CY, cs, float(new_height(X, Y, PL)[0])])
            struct.pack_into('<H', blob, H + 0x3C, holes); HOLES[0] += nh
        # refs
        ofsR = u32(0x20); base = ofsR if blob[ofsR:ofsR + 4] == b'FRCM' else ofsR + H
        assert blob[base:base + 4] == b'FRCM', 'MCRF not found'
        nD, nW = u32(0x10), u32(0x38); rsz = struct.unpack_from('<I', blob, base + 4)[0]
        refs = list(struct.unpack_from('<%dI' % (nD + nW), blob, base + 8))
        dr = [oldD[i] for i in refs[:nD] if i in oldD]; wr = [oldW[i] for i in refs[nD:] if i in oldW]
        cx0, cy0 = wx, wy                      # the chunk's NW corner
        for k in newD:
            X, Y = C - D2[k][4], C - D2[k][2]
            if cx0 - T / 16 < X <= cx0 and cy0 - T / 16 < Y <= cy0: dr.append(k)
        if manorW is not None and WXlo < cx0 and WXhi > cx0 - T / 16 and WYlo < cy0 and WYhi > cy0 - T / 16: wr.append(manorW)
        newrefs = struct.pack('<%dI' % (len(dr) + len(wr)), *(dr + wr))
        delta = len(newrefs) - rsz
        blob[base:base + 8 + rsz] = b'FRCM' + struct.pack('<I', len(newrefs)) + newrefs
        for fo in (0x14, 0x18, 0x1C, 0x24, 0x2C, 0x58, 0x60):
            v = u32(fo)
            if v and v > ofsR: struct.pack_into('<I', blob, H + fo, v + delta)
        struct.pack_into('<I', blob, H + 0x10, len(dr)); struct.pack_into('<I', blob, H + 0x38, len(wr))
        struct.pack_into('<I', blob, 4, len(blob) - 8)
        out_mcnk.append(bytes(blob))
    # --- reassemble ---
    newtop = {'MMDX': mmdx, 'MMID': struct.pack('<%dI' % len(mmid), *mmid), 'MWMO': mwmo, 'MWID': struct.pack('<%dI' % len(mwid), *mwid),
              'MDDF': b''.join(struct.pack('<II3f3fHH', *d) for d in D2), 'MODF': b''.join(bytes(w_) for w_ in W2)}
    out = bytearray(); pos = {}; mi = 0; mcnk_pos = []
    for tg, p in top:
        if tg == 'MCNK':
            mcnk_pos.append((len(out), len(out_mcnk[mi]))); out += out_mcnk[mi]; mi += 1; continue
        pos[tg] = len(out); out += chunk_bytes(tg, newtop.get(tg, p))
    mh = pos['MHDR'] + 8
    for k, tg in enumerate(['MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF']):
        struct.pack_into('<I', out, mh + 4 + 4 * k, pos[tg] - mh if tg in pos else 0)
    mc = pos['MCIN'] + 8
    for k, (o, n) in enumerate(mcnk_pos): struct.pack_into('<II', out, mc + 16 * k, o, n)
    open(dst, 'wb').write(out)
    print('  %s: %d chunks reshaped, %d manor doodads, manor WMO %s, %d -> %d bytes' % (os.path.basename(dst), nchanged, len(newD), 'yes' if manorW is not None else 'no', len(b), len(out)))
    return len(newD)

# ---------------- server height tiles ----------------
def edit_map(src, dst, gx, gy, floors):
    b = bytearray(open(src, 'rb').read())
    magic, ver, ao, asz, ho, hsz, lo_, lsz, hoo, hos = struct.unpack_from('<4s4s8I', b, 0)
    fc, fl, gh, gm = struct.unpack_from('<4sIff', b, ho); assert fl & 2 and not fl & 1, 'only the int16 height layout is handled'
    o9 = ho + 16; o8 = o9 + 129 * 129 * 2
    V9 = np.frombuffer(bytes(b[o9:o8]), '<u2').reshape(129, 129) * (gm - gh) / 65535 + gh
    V8 = np.frombuffer(bytes(b[o8:o8 + 128 * 128 * 2]), '<u2').reshape(128, 128) * (gm - gh) / 65535 + gh
    Xtop, Ytop = (32 - gx) * T, (32 - gy) * T
    def fix(Vg, off):
        n = Vg.shape[0]; ii, jj = np.mgrid[0:n, 0:n]; X = Xtop - (ii + off) * UNIT; Y = Ytop - (jj + off) * UNIT
        out = new_height(X.ravel(), Y.ravel(), Vg.ravel()).reshape(n, n)
        sel = (X >= CX + M['bbox'][0][0]) & (X <= CX + M['bbox'][1][0]) & (Y >= CY + M['bbox'][0][1]) & (Y <= CY + M['bbox'][1][1])
        for i, j in zip(*np.where(sel)):
            z = floor_height_at(floors, X[i, j], Y[i, j])
            if z is not None: out[i, j] = max(out[i, j], z)
        return out
    N9 = fix(V9, 0.0); N8 = fix(V8, 0.5)
    assert N9.min() >= gh - 0.01 and N9.max() <= gm + 0.01
    q = lambda A: np.clip(np.round((A - gh) / (gm - gh) * 65535), 0, 65535).astype('<u2').tobytes()
    b[o9:o8] = q(N9); b[o8:o8 + 128 * 128 * 2] = q(N8)
    open(dst, 'wb').write(b); print('  map %s: changed %.0f%% of points' % (os.path.basename(dst), 100 * (np.abs(N9 - V9) > 0.01).mean()))

if __name__ == '__main__':
    EXT = '/mnt/user-data/uploads/New folder/_download/extract/'; OUT = '/tmp/wmo/out/'
    os.makedirs(OUT + 'World/Maps/Azeroth', exist_ok=True); os.makedirs(OUT + 'server/maps', exist_ok=True)
    tiles = [(int(a), int(b_)) for a, b_ in (s.split('_') for s in sys.argv[1:])] or [(33, 48), (34, 48), (33, 49), (34, 49)]
    total = 0; HOLES = [0]; PATCHES = []; COVER, STEPS = ground_cover()
    for tx, ty in tiles:
        name = 'World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty)
        src = EXT + 'patch/' + name if os.path.exists(EXT + 'patch/' + name) else EXT + name
        print('tile', tx, ty, 'from', 'patch.MPQ' if 'patch/' in src else 'terrain.MPQ')
        total += edit_adt(src, OUT + name, tx, ty, M['doodads'])
    print('doodads placed', total, 'of', len(M['doodads']), '; terrain hole blocks', HOLES[0], '; paving cells', len(PATCHES))
    if not os.path.exists('/tmp/wmo/out/patches.json'): json.dump(PATCHES, open('/tmp/wmo/out/patches.json', 'w'))
    floors = manor_ground_floors()
    for tx, ty in tiles:
        n = '000%02d%02d.map' % (ty, tx)
        edit_map('/mnt/user-data/uploads/New folder/AzerothSolo/server/data/maps/' + n + '.before-manor', OUT + 'server/maps/' + n, ty, tx, floors)
