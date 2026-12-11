# EXTRA hook for rv_x.py: draws the cached doodads (DD env: json from dd_cache.py), merged per model, textures alpha-clipped
import json, math, numpy as np
_inst = json.load(open(os.environ['DD'])); _by = {}
for _i in _inst: _by.setdefault(_i['f'], []).append(_i)
_mats = {}
def _mat(png):
    n = png.upper()
    if any(k in n for k in ('LEAF', 'LEAVES', 'CANOPY', 'BRANCH', 'NEEDLE', 'FOLIAGE', 'BUSH', 'GRASS', 'FERN', 'PINE', 'WEB', 'TALLCOMP', 'SHRUB')):
        m = bpy.data.materials.new('leaf' + n); m.diffuse_color = (0.20, 0.34, 0.13, 0.28)
        for a, v in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED')):
            try: setattr(m, a, v)
            except Exception: pass
        return m
    elif any(k in n for k in ('TRUNK', 'BARK', 'ROOT', 'STUMP', 'LOG')): col = (0.30, 0.22, 0.14)
    elif any(k in n for k in ('METAL', 'IRON', 'LAMP', 'POST', 'LANTERN')): col = (0.18, 0.18, 0.19)
    elif any(k in n for k in ('GLASS', 'LIGHT', 'FLAME', 'GLOW')): col = (0.95, 0.80, 0.45)
    elif any(k in n for k in ('SACK', 'GRAIN', 'BURLAP', 'CLOTH')): col = (0.66, 0.58, 0.42)
    elif any(k in n for k in ('ROCK', 'STONE')): col = (0.42, 0.40, 0.37)
    elif any(k in n for k in ('FLOWER', 'PURPLE')): col = (0.55, 0.30, 0.65)
    else: col = (0.50, 0.37, 0.24)
    return R.mat_color(col)
for _f, _L in _by.items():
    _z = np.load(_f); V0, F0, UV0, M0, P0 = _z['V'], _z['F'], _z['UV'], _z['M'], _z['P']
    VV = []; FF = []; UU = []; MM = []
    for k, it in enumerate(_L):
        yaw = math.radians(it['rot'][1] - 180.0); c, s = math.cos(yaw), math.sin(yaw); sc = it['s']
        W = np.c_[(V0[:, 0] * c - V0[:, 1] * s) * sc + it['X'], (V0[:, 0] * s + V0[:, 1] * c) * sc + it['Y'], V0[:, 2] * sc + it['Z']]
        FF.append(F0 + k * len(V0)); VV.append(W); UU.append(UV0); MM.append(M0)
    R.mesh('dd', np.vstack(VV), np.vstack(FF), np.c_[np.vstack(UU)[:, 0], 1 - np.vstack(UU)[:, 1]], [_mat(str(p)) for p in P0], np.concatenate(MM))
