"""Valemont Manor as one WMO (v17): the hall, passages and every building as exterior groups, the garden pond as an MLIQ
group. Writes the root + group files and manor.json (doodad placements, origin) for the ADT step."""
import os, sys, json, math, struct, numpy as np
sys.path.insert(0, '/tmp/wmo')
exec(open('/tmp/wmo/build_manor.py').read())
import textures as TX, wmoread
TEXMAP = json.load(open('/tmp/wmo/vm_tex/map.json')); RC = TEXMAP['recolor']; CU = TEXMAP['custom']
OUTDIR = '/tmp/wmo/out/'; WMODIR = 'World\\wmo\\Azeroth\\Buildings\\Valemont\\'; ROOT = WMODIR + 'ValemontManor.wmo'
os.makedirs(OUTDIR + WMODIR.replace('\\', '/'), exist_ok=True)

# ---------------- materials ----------------
MOTX = bytearray(); MOTX_OFS = {}
def motx(path):
    if path not in MOTX_OFS:
        MOTX_OFS[path] = len(MOTX); b = path.encode('latin1') + b'\0'
        b += b'\0' * ((-len(b)) % 4); MOTX.extend(b)
    return MOTX_OFS[path]
motx('')  # offset 0: the empty name, for "no second texture"
MATS = []; MAT_IX = {}
def material(key, tex, flags=0, blend=0, template=None, tex2=None):
    if key in MAT_IX: return MAT_IX[key]
    raw = bytearray(template if template is not None else bytes(64))
    if template is None: struct.pack_into('<III', raw, 0, flags, 0, blend)
    struct.pack_into('<I', raw, 12, motx(tex))
    struct.pack_into('<I', raw, 24, motx(tex2) if tex2 else 0)
    MAT_IX[key] = len(MATS); MATS.append(bytes(raw)); return MAT_IX[key]
UNLIT, UNFOGGED, TWOSIDED = 0x1, 0x2, 0x4
def src_material(key, mi):
    """a source building material, its texture swapped for the purple recolour"""
    S = load_src(key); m = S['momt'][mi]; tex = S['T'][mi]; tex2 = None
    r, _ = wmoread.read(SRC[key]); tex2 = r['motx'].get(m['tex2']) if m['tex2'] else None
    return material(('src', key, mi), RC.get(tex, tex), template=m['raw'], tex2=tex2)
# custom geometry: material name -> (texture, flags, blend, yards per texture repeat, MOPY flags)
WALLT = RC['DUNGEONS\\TEXTURES\\WALLS\\MM_STRMWND_WALL_02.BLP']; ROOFT = RC['DUNGEONS\\TEXTURES\\ROOF\\MM_STRMWND_ROOF_02.BLP']
WOODT = RC['DUNGEONS\\TEXTURES\\TRIM\\MM_STRMWND_SUPPORTS_01.BLP']; STONET = RC['DUNGEONS\\TEXTURES\\TRIM\\MM_DUSKWOOD_STONEBASE_01.BLP']
FLOORT = RC['DUNGEONS\\TEXTURES\\FLOOR\\MM_STREET_02.BLP']; DOORT = RC['DUNGEONS\\TEXTURES\\DOOR\\MM_STRMWND_DOORS_01.BLP']
R, D = 0x20, 0x24     # MOPY: rendered and collides / rendered decoration (the player walks through, the camera does not)
CUSTOM = {'hallwall': (WALLT, 0, 0, 6.0, R), 'pillar': (WALLT, 0, 0, 3.0, R), 'p_ROOF': (ROOFT, TWOSIDED, 0, 5.0, R),
          'wframe': (WOODT, 0, 0, 2.0, D), 'beam': (WOODT, 0, 0, 3.0, R), 'iron': (WOODT, 0, 0, 1.0, D), 'bridge': (WOODT, 0, 0, 3.0, R),
          'doorwood': (DOORT, 0, 0, 5.5, D), 'cfloor': (FLOORT, 0, 0, 4.0, R), 'landing': (STONET, 0, 0, 6.0, R),
          'pedestal': (STONET, 0, 0, 3.0, R), 'fstone': (STONET, 0, 0, 3.0, R), 'plaque': (WOODT, 0, 0, 2.0, D),
          'checker': (CU['checker'], 0, 0, 8.0, R), 'runner': (CU['runner'], 0, 0, 3.0, D), 'goldtrim': (CU['gold'], 0, 0, 1.5, D),
          'gold': (CU['gold'], 0, 0, 0.6, D), 'firebox': (CU['black'], 0, 0, 2.0, R), 'fire': (CU['fire'], UNLIT | TWOSIDED, 0, 1.0, D),
          'p_WND_EXT': (CU['glass'], UNLIT | TWOSIDED, 0, 3.0, D), 'lantern': (CU['glass'], UNLIT | TWOSIDED, 0, 4.0, R),
          'banner': (CU['banner'], TWOSIDED, 1, None, D)}
for slug in PLAQUES: CUSTOM['plaque_' + slug] = (CU['plaque_' + slug], TWOSIDED, 0, None, D)

# ---------------- triangles, grouped ----------------
class Group:
    def __init__(s, name): s.name = name; s.tris = []   # (p[3,3], n[3,3], uv[3,2], material or 255, mopy)
GROUPS = {}
def grp(name):
    if name not in GROUPS: GROUPS[name] = Group(name)
    return GROUPS[name]
# 1) the buildings and the wall, with their own UVs and face flags
for pc in PIECES:
    key = pc['key']; src_key = 'WALL' if key in ('post', 'seg') else key; g = grp('wall' if src_key == 'WALL' else key)
    V, N, UV, F, M, P, O = pc['V'], pc['N'], pc['UV'], pc['F'], pc['M'], pc['P'], pc['O']
    tri = V[F]; nz = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nz = nz[:, 2] / (np.linalg.norm(nz, axis=1) + 1e-9)
    for i in range(len(F)):
        a, b, c = F[i]; m = int(M[i])
        if m == 255: mi = 255
        elif key in CHECKER_KEYS and not O[i] and nz[i] > 0.9:            # the indoor floors: checkered marble
            mi = material('checker', CU['checker'])
            p3 = tri[i]; uv = p3[:, :2] / 8.0
            g.tris.append((p3, N[[a, b, c]], uv, mi, int(P[i]))); continue
        else: mi = src_material(src_key, m)
        g.tris.append((tri[i], N[[a, b, c]], UV[[a, b, c]], mi, int(P[i])))
# 2) everything modelled in the scene: hall, passages, portico, fireplaces, banners, plaques, trims
SKIP_MATS = {'grass', 'water'}
def box_uv(p, n, scale):
    ax = int(np.argmax(np.abs(n)))
    if ax == 2: return p[:, [0, 1]] / scale
    if ax == 0: return np.c_[p[:, 1], -p[:, 2]] / scale
    return np.c_[p[:, 0], -p[:, 2]] / scale
for o in scn.objects:
    if o.type != 'MESH': continue
    me = o.data; mats = [m.name if m else '' for m in me.materials]
    if not mats or all(m.split('.')[0] in SKIP_MATS for m in mats): continue
    A = np.array(o.matrix_world); Vw = np.array([v.co[:] for v in me.vertices]) @ A[:3, :3].T + A[:3, 3]
    uvl = me.uv_layers[0].data if me.uv_layers else None
    gname = 'hall'
    for poly in me.polygons:
        mname = mats[poly.material_index].split('.')[0] if mats else ''
        if mname in SKIP_MATS: continue
        if mname not in CUSTOM: raise KeyError('no material for ' + mname)
        tex, fl, bl, scale, mopy = CUSTOM[mname]; mi = material(mname, tex, fl, bl)
        idx = list(poly.vertices); lidx = list(poly.loop_indices)
        for k in range(1, len(idx) - 1):
            ii = [idx[0], idx[k], idx[k + 1]]; ll = [lidx[0], lidx[k], lidx[k + 1]]
            p3 = Vw[ii]; n = np.cross(p3[1] - p3[0], p3[2] - p3[0]); ln = np.linalg.norm(n)
            if ln < 1e-8: continue
            n = n / ln
            uv = np.array([uvl[l].uv[:] for l in ll]) if (uvl is not None and scale is None) else box_uv(p3, n, scale or 4.0)
            grp(gname).tris.append((p3, np.repeat(n[None], 3, 0), uv, mi, mopy))
if os.path.exists('/tmp/wmo/out/patches.json'):          # paving where the ground was opened over the cellar stairs
    mi = material('cfloor', CUSTOM['cfloor'][0])
    for x0, y0, cs, z in json.load(open('/tmp/wmo/out/patches.json')):
        q = np.array([[x0, y0, z], [x0 - cs, y0, z], [x0 - cs, y0 - cs, z], [x0, y0 - cs, z]])
        for tri in ((0, 1, 2), (0, 2, 3)):
            p3 = q[list(tri)]; grp('hall').tris.append((p3, np.repeat([[0, 0, 1.0]], 3, 0), p3[:, :2] / 4.0, mi, R))
print({k: len(g.tris) for k, g in GROUPS.items()}, 'materials', len(MATS))

# ---------------- write ----------------
def chunk(tag, payload): return tag[::-1].encode() + struct.pack('<I', len(payload)) + payload
def write_group(gi, g, name_ofs, liquid=None):
    rend = [t for t in g.tris if t[3] != 255]; coll = [t for t in g.tris if t[3] == 255]
    rend.sort(key=lambda t: t[3])
    verts = []; normals = []; uvs = []; idx = []; mopy = []; batches = []
    i = 0
    while i < len(rend):
        m = rend[i][3]; j = i
        while j < len(rend) and rend[j][3] == m: j += 1
        vmap = {}; v0 = len(verts); i0 = len(idx)
        for t in rend[i:j]:
            for k in range(3):
                key = (tuple(np.round(t[0][k], 4)), tuple(np.round(t[1][k], 3)), tuple(np.round(t[2][k], 4)))
                if key not in vmap:
                    vmap[key] = len(verts); verts.append(t[0][k]); normals.append(t[1][k]); uvs.append(t[2][k])
                idx.append(vmap[key])
            mopy.append((t[4], m))
        P_ = np.array(verts[v0:]); lo = np.floor(P_.min(0)).astype(int); hi = np.ceil(P_.max(0)).astype(int)
        batches.append((lo, hi, i0, len(idx) - i0, v0, len(verts) - 1, m)); i = j
    vmap = {}
    for t in coll:
        for k in range(3):
            key = tuple(np.round(t[0][k], 4))
            if key not in vmap: vmap[key] = len(verts); verts.append(t[0][k]); normals.append(np.array([0, 0, 1.0])); uvs.append(np.zeros(2))
            idx.append(vmap[key])
        mopy.append((t[4], 255))
    assert len(verts) < 65536, (g.name, len(verts))
    V = np.array(verts, np.float32); lo = V.min(0); hi = V.max(0)
    flags = 0x1 | 0x8 | (0x1000 if liquid else 0)
    hdr = struct.pack('<III6fHHHHHH4sIIII', name_ofs, 0, flags, *lo, *hi, 0, 0, 0, 0, len(batches), 0, bytes(4), 0xF, 0, 0, 0)
    assert len(hdr) == 0x44
    sub = chunk('MOPY', b''.join(struct.pack('<BB', f, m) for f, m in mopy))
    sub += chunk('MOVI', np.array(idx, '<u2').tobytes()) + chunk('MOVT', V.astype('<f4').tobytes())
    sub += chunk('MONR', np.array(normals, '<f4').tobytes()) + chunk('MOTV', np.array(uvs, '<f4').tobytes())
    sub += chunk('MOBA', b''.join(struct.pack('<6hIHHHBB', *np.clip(lo_, -32768, 32767), *np.clip(hi_, -32768, 32767), s, c, a, b, 0, m) for lo_, hi_, s, c, a, b, m in batches))
    nf = len(idx) // 3
    sub += chunk('MOBN', struct.pack('<HhhHIf', 4, -1, -1, nf, 0, 0.0)) + chunk('MOBR', np.arange(nf, dtype='<u2').tobytes())
    if liquid: sub += chunk('MLIQ', liquid)
    data = chunk('MVER', struct.pack('<I', 17)) + chunk('MOGP', hdr + sub)
    open(OUTDIR + (WMODIR + 'ValemontManor_%03d.wmo' % gi).replace('\\', '/'), 'wb').write(data)
    return flags, lo, hi
# the pond: still water over the dug-out garden hollow
STEP = 533.3333 / 128; nt = int(math.ceil((2 * POND_R + 4) / STEP)); base = (GARDEN[0] - nt * STEP / 2, GARDEN[1] - nt * STEP / 2, PLATEAU - 0.5)
tiles = bytearray(); verts_ = bytearray()
for j in range(nt + 1):
    for i in range(nt + 1): verts_ += struct.pack('<BBBBf', 160, 0, 0, 0, base[2])
for j in range(nt):
    for i in range(nt):
        cx_, cy_ = base[0] + (i + 0.5) * STEP, base[1] + (j + 0.5) * STEP
        tiles.append(0x44 if math.hypot(cx_ - GARDEN[0], cy_ - GARDEN[1]) < POND_R + 0.6 else 0x0F)
mat_water = material('waterbed', FLOORT)
MLIQ = struct.pack('<IIII3fH', nt + 1, nt + 1, nt, nt, *base, mat_water) + bytes(verts_) + bytes(tiles)
pond = grp('pond')
for (dx, dy) in ((0, 0),):   # a single invisible-ish anchor triangle under the water keeps the group's bounds honest
    c0 = np.array([GARDEN[0], GARDEN[1], PLATEAU - 3.2])
    pond.tris.append((np.array([c0 + [-POND_R, -POND_R, 0], c0 + [POND_R, -POND_R, 0], c0 + [0, POND_R, 0]]), np.repeat([[0, 0, 1.0]], 3, 0), np.zeros((3, 2)), mat_water, 0x24))
# split any group past ~60k vertices (the wall ring) by triangle order
order = ['hall', 'GHB', 'GHA', 'TOWER', 'STABLE', 'GREEN', 'CRYPT', 'wall', 'pond']
final = []
for nm in order:
    g = GROUPS.get(nm)
    if g is None: continue
    if len(g.tris) * 3 > 60000:
        n = int(math.ceil(len(g.tris) * 3 / 60000)); per = int(math.ceil(len(g.tris) / n))
        cent = np.array([t[0].mean(0) for t in g.tris]); ang = np.arctan2(cent[:, 1], cent[:, 0]); o_ = np.argsort(ang)   # contiguous arcs of the ring
        for k in range(n):
            h = Group('%s%d' % (nm, k)); h.tris = [g.tris[q] for q in o_[k * per:(k + 1) * per]]; final.append(h)
    else: final.append(g)
MOGN = bytearray(b'\0\0'); gofs = []
for g in final: gofs.append(len(MOGN)); MOGN += g.name.encode() + b'\0'
MOGN += b'\0' * ((-len(MOGN)) % 4)
MOGI = bytearray(); allo = []; alhi = []
for gi, g in enumerate(final):
    fl, lo, hi = write_group(gi, g, gofs[gi], MLIQ if g.name == 'pond' else None)
    MOGI += struct.pack('<I6fi', fl, *lo, *hi, -1); allo.append(lo); alhi.append(hi)
LO = np.min(allo, 0); HI = np.max(alhi, 0)
r_, _ = wmoread.read(SRC['GHB']); ghb_root = wmoread.mpq.read_chain(wmoread.ARCS, SRC['GHB'])
MFOG = next(p for t, p in wmoread.chunks(ghb_root) if t == 'MFOG')[:48]
mohd = struct.pack('<7I4sI6fHH', len(MATS), len(final), 0, 0, 0, 0, 1, bytes((0x30, 0x24, 0x30, 0xFF)), 0, *LO, *HI, 0, 0)
assert len(mohd) == 64
root = chunk('MVER', struct.pack('<I', 17)) + chunk('MOHD', mohd) + chunk('MOTX', bytes(MOTX)) + chunk('MOMT', b''.join(MATS))
root += chunk('MOGN', bytes(MOGN)) + chunk('MOGI', bytes(MOGI)) + chunk('MOSB', bytes(4)) + chunk('MOPV', b'') + chunk('MOPT', b'') + chunk('MOPR', b'')
root += chunk('MOVV', b'') + chunk('MOVB', b'') + chunk('MOLT', b'') + chunk('MODS', b'Set_$DefaultGlobal'.ljust(20, b'\0') + struct.pack('<III', 0, 0, 0))
root += chunk('MODN', b'') + chunk('MODD', b'') + chunk('MFOG', MFOG)
open(OUTDIR + ROOT.replace('\\', '/'), 'wb').write(root)
# the placements and numbers the terrain step needs
json.dump(dict(root=ROOT, origin=[float(CX), float(CY), 0.0], bbox=[LO.tolist(), HI.tolist()], plateau=float(PLATEAU), level=float(LEVEL),
               garden=GARDEN.tolist(), pond_r=POND_R, doodads=DOOD, skipped=[list(map(str, s)) for s in SKIPPED],
               textures=sorted(set(p for p in MOTX_OFS if p.startswith(TX.MPQDIR))), groups=[g.name for g in final],
               hall_floor=float(F0), cq=CQ, doors=[{k:(float(v) if isinstance(v,(float,int,np.floating)) else v) for k,v in d.items()} for d in DOORS]), open('/tmp/wmo/out/manor.json', 'w'))
print('WMO', len(final), 'groups', [(g.name, len(g.tris)) for g in final], 'bbox', LO.round(1), HI.round(1))
