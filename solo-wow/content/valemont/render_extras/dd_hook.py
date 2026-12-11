# EXTRA hook for rv_x.py: draws the cached doodads (DD env: json from dd_cache.py), merged per model, textures alpha-clipped
import json, math, numpy as np
_inst = json.load(open(os.environ['DD'])); _by = {}
for _i in _inst: _by.setdefault(_i['f'], []).append(_i)
_mats = {}
def _blend(name, col, alpha):
    m = bpy.data.materials.new(name); m.diffuse_color = col + (alpha,)
    for a, v in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED')):
        try: setattr(m, a, v)
        except Exception: pass
    return m
def _mat(png):
    n = png.upper()
    if n in _mats: return _mats[n]
    has = lambda *ks: any(k in n for k in ks)
    if has('BARS'): m = _blend('bars' + n, (0.06, 0.06, 0.07), 0.45)
    elif has('LEAF', 'LEAVES', 'CANOPY', 'BRANCH', 'NEEDLE', 'FOLIAGE', 'BUSH', 'GRASS', 'FERN', 'PINE', 'WEB', 'TALLCOMP', 'SHRUB', 'CEMETERY01', 'VINE'):
        m = _blend('leaf' + n, (0.20, 0.34, 0.13), 0.28)
    elif has('TRUNK', 'BARK', 'ROOT', 'STUMP', 'LOG'): m = R.mat_color((0.30, 0.22, 0.14))
    elif has('CEMETARYGATE', 'METAL', 'IRON', 'LANTERN', 'CHAIN'): m = R.mat_color((0.10, 0.10, 0.11))
    elif has('CANDELBRA', 'BRASS'): m = R.mat_color((0.45, 0.35, 0.12))
    elif has('GLASS', 'LIGHT', 'FLAME', 'GLOW'): m = R.mat_color((0.95, 0.80, 0.45))
    elif has('SACK', 'GRAIN', 'BURLAP', 'CLOTH'): m = R.mat_color((0.66, 0.58, 0.42))
    elif has('LION', 'STATUE', 'STORMWIND', 'FOUNTAIN', 'FACADE', 'STONE', 'ROCK', 'ARCHES', 'MARBLE', 'FOUNDATION'): m = R.mat_color((0.56, 0.54, 0.51))
    elif has('FLOWER', 'PURPLE'): m = R.mat_color((0.55, 0.30, 0.65))
    else: m = R.mat_color((0.50, 0.37, 0.24))
    _mats[n] = m; return m
for _f, _L in _by.items():
    _z = np.load(_f); V0, F0, UV0, M0, P0 = _z['V'], _z['F'], _z['UV'], _z['M'], _z['P']
    VV = []; FF = []; UU = []; MM = []
    for k, it in enumerate(_L):
        yaw = math.radians(it['rot'][1] - 180.0); c, s = math.cos(yaw), math.sin(yaw); sc = it['s']
        W = np.c_[(V0[:, 0] * c - V0[:, 1] * s) * sc + it['X'], (V0[:, 0] * s + V0[:, 1] * c) * sc + it['Y'], V0[:, 2] * sc + it['Z']]
        FF.append(F0 + k * len(V0)); VV.append(W); UU.append(UV0); MM.append(M0)
    R.mesh('dd', np.vstack(VV), np.vstack(FF), np.c_[np.vstack(UU)[:, 0], 1 - np.vstack(UU)[:, 1]], [_mat(str(p)) for p in P0], np.concatenate(MM))
