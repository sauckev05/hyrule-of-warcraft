# EXTRA hook: the two-floor massing (MASS env json, MV env 'G' or 'U', CUT env: shells cut at this height)
import bmesh
for _o in list(bpy.data.objects):
    if _o.type == 'MESH' and _o.name.startswith('manor'):
        _bm = bmesh.new(); _bm.from_mesh(_o.data)
        bmesh.ops.bisect_plane(_bm, geom=_bm.verts[:] + _bm.edges[:] + _bm.faces[:], plane_co=(0, 0, float(os.environ['CUT'])), plane_no=(0, 0, 1), clear_outer=True)
        _bm.to_mesh(_o.data); _bm.free()
import json, math, numpy as np
from shapely.geometry import Polygon
from shapely.ops import triangulate
_m = json.load(open(os.environ['MASS'])); _v = os.environ['MV']
_CX, _CY = -9124.162011439184, -1040.2726065515856
def _hex(h):
    h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
_cols = []; _V = []; _F = []; _M = []
def _ci(c):
    if c not in _cols: _cols.append(c)
    return _cols.index(c)
def _tri(a, b, c, col): n = len(_V); _V.extend([a, b, c]); _F.append((n, n + 1, n + 2)); _M.append(_ci(col))
def _quad(a, b, c, d, col, two=True):
    _tri(a, b, c, col); _tri(a, c, d, col)
    if two: _tri(a, c, b, col); _tri(a, d, c, col)
def _W(x, y, z): return (x + _CX, y + _CY, z)
def _box(x0, x1, y0, y1, z0, z1, col):
    p = [_W(x0, y0, z0), _W(x1, y0, z0), _W(x1, y1, z0), _W(x0, y1, z0), _W(x0, y0, z1), _W(x1, y0, z1), _W(x1, y1, z1), _W(x0, y1, z1)]
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): _quad(*[p[i] for i in f], col)
WALL = (0.86, 0.84, 0.80); STONE = (0.55, 0.53, 0.50)
for r in _m['rooms'][_v]:
    col = _hex(r['col']); z = r['z'] + 0.12
    for pd in r['polys']:
        ps = pd['ext']; q = Polygon(ps, pd['holes'])
        for t in triangulate(q):
            if not q.buffer(0.01).contains(t): continue
            c = list(t.exterior.coords)[:3]; _tri(*[_W(x, y, z) for x, y in c], col); _tri(*[_W(x, y, z) for x, y in c[::-1]], col)
        if r['name']:
            for ring in [ps] + pd['holes']:
                hgt = 1.1 if ring is not ps else 3.0          # a void's edge gets a railing height, not a wall
                for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
                    _quad(_W(ax, ay, z), _W(bx, by, z), _W(bx, by, z + hgt), _W(ax, ay, z + hgt), WALL)
for s in _m['stairs']:
    if isinstance(s, dict):
        a0, a1 = s['a'], s['a'] + 2 * math.pi / 14 + 0.02; c = s['c']; z = s['z']
        pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for r, a in ((s['r0'], a0), (s['r1'], a0), (s['r1'], a1), (s['r0'], a1))]
        _quad(*[_W(x, y, z) for x, y in pts], STONE); _quad(*[_W(x, y, z - 0.35) for x, y in pts], STONE)
    else:
        _box(*s, STONE)
_V = np.array(_V); R.mesh('massing', _V, np.array(_F), np.c_[_V[:, 0] / 3, _V[:, 1] / 3], [R.mat_color(c) for c in _cols], np.array(_M))
# labels lying on the floors, reading with north up
_tm = R.mat_color((0.06, 0.05, 0.05))
for r in _m['rooms'][_v]:
    if not r['name'] or not r['lab']: continue
    cu = bpy.data.curves.new('lab', 'FONT'); cu.body = r['name'].replace('\n', '\n'); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = float(os.environ.get('LABSIZE', 2.6)); cu.extrude = 0.05
    ob = bpy.data.objects.new('lab', cu); bpy.context.scene.collection.objects.link(ob)
    ob.location = _W(r['lab'][0], r['lab'][1], r['z'] + 0.3); ob.rotation_euler = (0, 0, -math.pi / 2)
    ob.data.materials.append(_tm)
