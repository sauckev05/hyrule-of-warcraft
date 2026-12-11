# EXTRA hook part 2: coloured boxes from villa_concept.py (BOX env)
import json, numpy as np
_b = json.load(open(os.environ['BOX'])); _mc = {}
_V = []; _F = []; _M = []; _cols = []
for name, col, x0, x1, y0, y1, z0, z1 in _b['boxes']:
    col = tuple(col)
    if col not in _cols: _cols.append(col)
    X0, X1 = x0 + _b['CX'], x1 + _b['CX']; Y0, Y1 = y0 + _b['CY'], y1 + _b['CY']
    b = len(_V)
    _V += [(X0, Y0, z0), (X1, Y0, z0), (X1, Y1, z0), (X0, Y1, z0), (X0, Y0, z1), (X1, Y0, z1), (X1, Y1, z1), (X0, Y1, z1)]
    for f in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)):
        _F.append(tuple(b + i for i in f)); _M.append(_cols.index(col))
_V = np.array(_V); R.mesh('boxes', _V, np.array(_F), np.c_[_V[:, 0] / 3, _V[:, 1] / 3], [R.mat_color(c) for c in _cols], np.array(_M))
