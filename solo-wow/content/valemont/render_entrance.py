"""Preview renders of the manor's way in (entrance.py): terrain of tile 33_49 coloured by its texture layers, the lake and
stream water, the manor WMO (with its own VM_ textures), the Caer Darrow stone bridge, the Elwynn footbridge and simple
stand-ins for the trees. Workbench renders, no game textures for the terrain or the bridges (those live in texture.MPQ).
    python3 render_entrance.py <dir with World/...> <out prefix> [before]
"""
import sys, os, math, struct, glob, numpy as np
import bpy
from mathutils import Vector
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import entrance as E, wmoread

TEXDIR = '/tmp/mv/World/wmo/Azeroth/Buildings/Valemont/'
TERRAIN_COL = {'grass': (0.22, 0.40, 0.12), 'flower': (0.26, 0.42, 0.14), 'cobble': (0.50, 0.48, 0.45), 'dirt': (0.42, 0.32, 0.20),
               'rock': (0.40, 0.38, 0.35), 'scrub': (0.30, 0.38, 0.16)}
def tcol(name):
    n = name.lower()
    for k in ('cobble', 'dirt', 'rock', 'flower', 'scrub', 'grass'):
        if k in n: return np.array(TERRAIN_COL[k])
    return np.array(TERRAIN_COL['grass'])

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = True; sh.shadow_intensity = 0.45; sh.show_cavity = True
    s.display.light_direction = (0.45, -0.35, 0.82)
    s.world = bpy.data.worlds.new('w'); s.world.color = (0.55, 0.68, 0.85); s.render.resolution_x = 1400; s.render.resolution_y = 860
    s.view_settings.view_transform = 'Standard'
    return s

_mat = {}
def mat_color(col, alpha=1.0):
    k = ('c', tuple(np.round(col, 3)), alpha)
    if k not in _mat:
        m = bpy.data.materials.new(str(k)); m.diffuse_color = (*col, alpha); m.use_nodes = True
        bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*col, 1); _mat[k] = m
    return _mat[k]
def mat_image(path, key=None):
    k = ('i', path)
    if k not in _mat:
        m = bpy.data.materials.new(os.path.basename(path)); m.use_nodes = True; nt = m.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
        nt.links.new(tex.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); _mat[k] = m
    return _mat[k]

def mesh(name, V, F, UV=None, mats=None, mat_idx=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update()
    if UV is not None:
        uvl = me.uv_layers.new(); li = np.array([l.vertex_index for l in me.loops]); uvl.data.foreach_set('uv', np.asarray(UV, float)[li].ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if mats:
        for m in mats: ob.data.materials.append(m)
        if mat_idx is not None: me.polygons.foreach_set('material_index', np.asarray(mat_idx, int))
    return ob

def blp_png(name):
    out = '/tmp/vb/tex/' + os.path.basename(name).rsplit('.', 1)[0] + '.png'
    if not os.path.exists(out):
        p = TEXDIR + os.path.basename(name)
        if not os.path.exists(p): return None
        os.makedirs('/tmp/vb/tex', exist_ok=True); Image.open(p).convert('RGB').save(out)
    return out

# ------------------------------------------------------------------ scene parts
def terrain(adt_path, X0, X1, Y0, Y1, tx=33, ty=49):
    XTOP, YTOP = (32 - ty) * E.T, (32 - tx) * E.T
    b = open(adt_path, 'rb').read(); top = E.top_chunks(b); mtex = [s for _, s in E.strtab(next(p for t, p in top if t == 'MTEX'))]
    img = np.zeros((1024, 1024, 3)); V = []; F = []; UV = []; WV = []; WF = []
    rng = np.random.default_rng(3); noise = 0.85 + 0.3 * rng.random((1024, 1024, 1))
    for t, p in top:
        if t != 'MCNK': continue
        ch = E.Chunk(E.chunk_bytes('MCNK', p))
        lay, al = ch.layers(); Wt = [np.ones((64, 64))]
        for a in al: Wt = [w * (1 - a) for w in Wt] + [a]
        col = sum(w[..., None] * tcol(mtex[l[0]])[None, None, :] for w, l in zip(Wt, lay))
        img[ch.iy * 64:ch.iy * 64 + 64, ch.ix * 64:ch.ix * 64 + 64] = col
        if not (X1 - 40 < ch.wx and ch.wx - E.CHUNK < X0 + 40 and Y1 - 40 < ch.wy and ch.wy - E.CHUNK < Y0 + 40): continue
        h = ch.heights(); Xs, Ys = ch.points(); base = len(V)
        for x, y, z in zip(Xs, Ys, h): V.append((x, y, z)); UV.append(((YTOP - y) / E.T, 1 - (XTOP - x) / E.T))
        holes = struct.unpack_from('<H', ch.hdr, 0x3C)[0]
        for r in range(8):
            for c in range(8):
                if holes & (1 << ((r // 2) * 4 + c // 2)): continue
                a = base + r * 17 + c; b_ = a + 1; cc = a + 17; d = cc + 1; m = base + r * 17 + 9 + c
                F += [(a, m, b_), (b_, m, d), (d, m, cc), (cc, m, a)]
        # water: the chunk's liquid heights, cells whose surface stands above the ground
        ofsL, szL = struct.unpack_from('<II', ch.hdr, 0x60)
        if szL > 8:
            q = ch.seg['Q']; p0 = 8
            Wl = np.array([struct.unpack_from('<f', q, p0 + 8 + i * 8 + 4)[0] for i in range(81)]).reshape(9, 9)
            fl = np.frombuffer(bytes(q[p0 + 8 + 648:p0 + 8 + 648 + 64]), 'u1').reshape(8, 8)
            Ho = np.array([h[r * 17:r * 17 + 9] for r in range(9)])
            for r in range(8):
                for c in range(8):
                    if (fl[r, c] & 0x0F) == 0x0F or Wl[r:r + 2, c:c + 2].max() > 1e30: continue
                    if Wl[r:r + 2, c:c + 2].mean() < Ho[r:r + 2, c:c + 2].min() - 0.05: continue
                    k = len(WV)
                    for rr, cc_ in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)): WV.append((ch.wx - rr * E.UNIT, ch.wy - cc_ * E.UNIT, Wl[rr, cc_] + 0.02))
                    WF.append((k, k + 1, k + 2, k + 3))
    img = np.clip(img * noise, 0, 1); path = '/tmp/vb/terrain_col_%d_%d.png' % (tx, ty); Image.fromarray((img * 255).astype(np.uint8)).save(path)
    _mat.pop(('i', path), None)
    if F: mesh('terrain', V, F, UV, [mat_image(path)])
    if WF: mesh('water', WV, WF, None, [mat_color((0.16, 0.33, 0.52))])
    return b, top

def trees(top, X0, X1, Y0, Y1):
    names = dict(E.strtab(next(p for t, p in top if t == 'MMDX'))); mmid = struct.unpack('<%dI' % (len(next(p for t, p in top if t == 'MMID')) // 4), next(p for t, p in top if t == 'MMID'))
    mddf = next(p for t, p in top if t == 'MDDF'); n = 0
    trunk = mat_color((0.30, 0.22, 0.14)); leaf = mat_color((0.16, 0.32, 0.10)); bush = mat_color((0.20, 0.36, 0.12)); rock = mat_color((0.42, 0.40, 0.37))
    for i in range(len(mddf) // 36):
        d = struct.unpack_from('<II3f3fHH', mddf, i * 36); X, Y, Z = E.C - d[4], E.C - d[2], d[3]; s = d[8] / 1024
        if not (X1 < X < X0 and Y1 < Y < Y0): continue
        nm = names.get(mmid[d[0]], '').lower()
        if 'tree' in nm and 'stump' not in nm and 'fallen' not in nm:
            hgt = (26 if 'canopy' in nm else 18) * s
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.6 * s, depth=hgt * 0.6, location=(X, Y, Z + hgt * 0.3)); bpy.context.object.data.materials.append(trunk)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=hgt * 0.32, location=(X, Y, Z + hgt * 0.72)); o = bpy.context.object; o.scale.z = 0.8; o.data.materials.append(leaf); n += 1
        elif 'bush' in nm or 'plant' in nm:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.3 * s, location=(X, Y, Z + 0.6 * s)); bpy.context.object.data.materials.append(bush)
        elif 'rock' in nm:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=2.2 * s, location=(X, Y, Z + 0.5 * s)); o = bpy.context.object; o.scale.z = 0.6; o.data.materials.append(rock)
    return n

def wmo_object(name, path_or_groups, place, colfun, root_tex=None):
    if isinstance(path_or_groups, str):
        r, g = wmoread.read(path_or_groups); f = wmoread.flat(r, g); texname = lambda m: r['motx'].get(r['momt'][m]['tex1'], '')
    else:
        f, texname = path_or_groups
    V = E.place(place, f['V']) if place else f['V']; F = f['F']; M = f['M']
    keep = np.array([len(set(t)) == 3 for t in F]); F = F[keep]; M = M[keep]; UV = f['UV']
    mats = []; idx = {}
    for m in sorted(set(int(x) for x in M)):
        tn = texname(m); png = blp_png(tn) if tn else None
        mats.append(mat_image(png) if png else mat_color(colfun(tn))); idx[m] = len(mats) - 1
    uv = np.c_[UV[:, 0], 1 - UV[:, 1]]
    return mesh(name, V, F, uv, mats, [idx[int(x)] for x in M])

def manor(d):
    import types
    sys.modules.setdefault('wmo_local', types.ModuleType('wmo_local'))
    rp = os.path.join(d, 'World/wmo/Azeroth/Buildings/Valemont/ValemontManor.wmo')
    root = open(rp if os.path.exists(rp) else '/tmp/mv/World/wmo/Azeroth/Buildings/Valemont/ValemontManor.wmo', 'rb').read()
    R = {t: p for t, p in wmoread.chunks(root)}; motx = wmoread.strtab(R['MOTX'])
    momt = [struct.unpack_from('<4I', R['MOMT'], i * 64) for i in range(len(R['MOMT']) // 64)]
    groups = []
    for gi in range(9):
        p = os.path.join(d, 'World/wmo/Azeroth/Buildings/Valemont/ValemontManor_%03d.wmo' % gi)
        if not os.path.exists(p): p = '/tmp/mv/World/wmo/Azeroth/Buildings/Valemont/ValemontManor_%03d.wmo' % gi
        gb = open(p, 'rb').read(); g = {'index': gi}
        for tag, pp in wmoread.chunks(gb):
            if tag != 'MOGP': continue
            g['flags'] = struct.unpack_from('<I', pp, 8)[0]
            for t2, q in wmoread.chunks(pp, 0x44):
                if t2 == 'MOPY': g['mopy'] = np.frombuffer(q, 'u1').reshape(-1, 2)
                elif t2 == 'MOVI': g['movi'] = np.frombuffer(q, '<u2').reshape(-1, 3)
                elif t2 == 'MOVT': g['movt'] = np.frombuffer(q, '<f4').reshape(-1, 3)
                elif t2 == 'MOTV': g['motv'] = np.frombuffer(q, '<f4').reshape(-1, 2)
                elif t2 == 'MONR': g['monr'] = np.frombuffer(q, '<f4').reshape(-1, 3)
        if 'movt' in g and gi != 8: groups.append(g)
    f = wmoread.flat({}, groups); f['V'] = f['V'] + np.array([E.CX, E.CY, 0.0])
    sel = f['M'] != 255; f['F'] = f['F'][sel]; f['M'] = f['M'][sel]
    texname = lambda m: motx.get(momt[m][3], '') if m < len(momt) else ''
    def col(tn):
        t = tn.upper()
        if 'ROOF' in t: return (0.25, 0.16, 0.33)
        if 'WOOD' in t or 'SUPPORT' in t: return (0.32, 0.22, 0.14)
        return (0.38, 0.32, 0.42)
    return wmo_object('manor', (f, texname), None, col)

def stone_col(tn):
    t = tn.upper()
    if 'WOOD' in t: return (0.36, 0.25, 0.15)
    if 'BRIDGE01' in t: return (0.47, 0.45, 0.42)
    k = sum(map(ord, t)) % 5; return tuple(np.array((0.40, 0.385, 0.36)) * (0.92 + 0.04 * k))
def wood_col(tn): return (0.42, 0.29, 0.17) if 'PLANK' in tn.upper() else (0.36, 0.25, 0.15)

def cam(loc, tgt, lens=32):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = 0.5; c.clip_end = 3000
    o = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o; return o

VIEWS = {
    'aerial':  ((-9470.0, -1120.0, 205.0), (-9330.0, -1020.0, 62.0), 30),
    'drive':   ((-9205.0, -1043.0, 74.5), (-9300.0, -1040.0, 72.0), 32),
    'landing': ((-9372.0, -1003.0, 72.0), (-9310.0, -1040.0, 72.0), 30),
    'side':    ((-9318.0, -1105.0, 80.0), (-9312.0, -1035.0, 68.0), 30),
    'joined':  ((-9395.0, -1075.0, 82.0), (-9335.0, -1020.0, 64.0), 30),
    'gate':    ((-9318.0, -1040.3, 98.0), (-9215.0, -1040.3, 66.0), 34),
}
def render(d, prefix, with_bridges=True, views=VIEWS):
    reset(); X0, X1, Y0, Y1 = -9200, -9640, -820, -1200
    for tx, ty in ((33, 48), (34, 48), (33, 49), (34, 49)):
        p = os.path.join(d, 'World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty))
        if not os.path.exists(p): p = '/tmp/mv/World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty)
        b, top = terrain(p, X0, X1, Y0, Y1, tx, ty); trees(top, X0, X1, Y0, Y1)
    manor(d)
    if with_bridges:
        wmo_object('stone', E.PLAGUE, E.STONE, stone_col)
        if E.WOOD: wmo_object('wood', E.FOOT, E.WOOD, wood_col)
    outs = []
    for k, (loc, tgt, lens) in views.items():
        cam(loc, tgt, lens); p = '%s_%s.png' % (prefix, k); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); outs.append(p)
    return outs

if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2], len(sys.argv) < 4)
