#!/usr/bin/env python3
"""Where the goblin's camp stands in every dungeon and raid (user, 2026-12-26: only at the beginning, a little camp with a
bonfire, an anvil and a forge). Reads the server's own walkable floor (data/mmaps) around each entrance spot of
dungeon_vendors.json and finds a corner where every piece stands on floor, near a wall, out of the way in and of the
enemies' sight. Writes content/goblin_camps.json.

    plan_goblin_camps.py <folder with the .mmtile files> <AreaTrigger.dbc> <socket> <db> [picture folder]
"""
import heapq
import json
import math
import os
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, '..', 'content')
CELL = 0.25
REACH = 34.0                    # how far from the way in the floor is looked at
N = int(2 * REACH / CELL)

# the camp's pieces: gameobject display, size, its half depth and half width at that size, the middle of its model
PIECES = {
    'forge':   dict(display=306, size=0.80, hx=0.95, hy=1.42, cx=0.80, cy=0.46),
    'anvil':   dict(display=273, size=0.85, hx=0.82, hy=0.50, cx=-0.25, cy=0.0),
    'bonfire': dict(display=200, size=0.55, hx=1.00, hy=1.05, cx=-0.14, cy=-0.09),
    'crate':   dict(display=275, size=1.0, hx=0.56, hy=0.75, cx=0.0, cy=0.0),
    'barrel':  dict(display=288, size=1.0, hx=0.44, hy=0.50, cx=0.0, cy=0.02),
}
LEVEL = dict(forge=0.7, anvil=0.4, bonfire=0.55, crate=0.4, barrel=0.35, goblin=0.45)   # how uneven the floor under each may be
# layouts: the camp's own frame, x = out into the room, y = to its left, the wall behind it at x = 0. (piece, x, y, turn)
LAYOUTS = [
    ('corner', 3.2, [('forge', 1.15, 2.6, 0.0), ('anvil', 2.9, 1.75, 1.2), ('goblin', 1.6, 0.0, 0.0), ('bonfire', 3.3, -1.9, 0.0),
                     ('crate', 0.8, -1.9, 0.2), ('barrel', 0.7, -3.1, 0.0)]),
    ('corner2', 3.2, [('forge', 1.15, -2.6, 0.0), ('anvil', 2.9, -1.75, -1.2), ('goblin', 1.6, 0.0, 0.0), ('bonfire', 3.3, 1.9, 0.0),
                      ('crate', 0.8, 1.9, -0.2), ('barrel', 0.7, 3.1, 0.0)]),
    ('wall', 2.2, [('forge', 1.1, 3.9, 0.0), ('anvil', 1.2, 1.7, 1.57), ('goblin', 1.1, 0.0, 0.0), ('bonfire', 1.2, -1.9, 0.0),
                   ('crate', 0.7, -3.8, 0.0), ('barrel', 0.7, -5.0, 0.0)]),
    ('small', 2.2, [('forge', 1.1, 2.7, 0.0), ('anvil', 1.0, 0.75, 1.57), ('goblin', 1.6, -0.55, 0.0), ('bonfire', 1.2, -2.2, 0.0)]),
]


def tile_triangles(path):
    """ground triangles of a tile in the world's x, y, z"""
    b = open(path, 'rb').read()
    o = 20
    h = struct.unpack_from('<3i2iI8i', b, o)            # magic version x y layer userId polys verts links dMeshes dVerts dTris bv offCon
    polys, verts, links, dmeshes, dverts, dtris = h[6:12]
    o += 100
    v = np.frombuffer(b, '<f4', verts * 3, o).reshape(-1, 3); o += verts * 12
    pol = [struct.unpack_from('<I6H6HHBB', b, o + i * 32) for i in range(polys)]; o += polys * 32
    o += links * 16                                     # 64-bit references
    dm = [struct.unpack_from('<IIBB2x', b, o + i * 12) for i in range(dmeshes)]; o += dmeshes * 12
    dv = np.frombuffer(b, '<f4', dverts * 3, o).reshape(-1, 3); o += dverts * 12
    dt = np.frombuffer(b, 'u1', dtris * 4, o).reshape(-1, 4)
    out = []
    for p, d in zip(pol, dm):
        count, area = p[14], p[15]
        if area >> 6 or area & 0x3f not in (10, 11):
            continue
        for t in range(d[1], d[1] + d[3]):
            out.append([v[p[1 + k]] if k < count else dv[d[0] + k - count] for k in map(int, dt[t][:3])])
    a = np.array(out, float).reshape(-1, 3, 3)
    return a[:, :, [2, 0, 1]]


class Floor:
    """the floor that can be walked to from the way in, as a grid of heights (one height a cell: the one walked to)"""
    def __init__(self, tris, start, shut=()):           # shut: the ways out, which nobody walks through
        self.ox, self.oy = start[0] - REACH, start[1] - REACH
        layers = {}
        near = (np.abs(tris[:, :, 0].mean(1) - start[0]) < REACH + 6) & (np.abs(tris[:, :, 1].mean(1) - start[1]) < REACH + 6) & (np.abs(tris[:, :, 2].mean(1) - start[2]) < 25)
        big = (tris[:, :, 0].min(1) < start[0] + REACH) & (tris[:, :, 0].max(1) > start[0] - REACH) & (tris[:, :, 1].min(1) < start[1] + REACH) & (tris[:, :, 1].max(1) > start[1] - REACH) & (np.abs(tris[:, :, 2].mean(1) - start[2]) < 25)
        for t in tris[near | big]:
            lo = np.floor((t[:, :2].min(0) - (self.ox, self.oy)) / CELL).astype(int)
            hi = np.ceil((t[:, :2].max(0) - (self.ox, self.oy)) / CELL).astype(int)
            lo, hi = np.maximum(lo, 0), np.minimum(hi, N - 1)
            if (hi < lo).any():
                continue
            gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1), indexing='ij')
            px, py = self.ox + (gx + .5) * CELL, self.oy + (gy + .5) * CELL
            (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = t
            det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
            if abs(det) < 1e-9:
                continue
            a = ((y2 - y3) * (px - x3) + (x3 - x2) * (py - y3)) / det
            c = ((y3 - y1) * (px - x3) + (x1 - x3) * (py - y3)) / det
            d = 1 - a - c
            ok = (a >= -1e-3) & (c >= -1e-3) & (d >= -1e-3)
            z = a * z1 + c * z2 + d * z3
            for i, j, zz in zip(gx[ok], gy[ok], z[ok]):
                layers.setdefault((i, j), []).append(zz)
        for x, y in shut:
            r = min(4.0, math.dist((x, y), start[:2]) - 0.75)
            for c in [c for c in layers if math.dist((self.ox + (c[0] + .5) * CELL, self.oy + (c[1] + .5) * CELL), (x, y)) < r]:
                del layers[c]
        self.z = np.full((N, N), np.nan)
        self.walk = np.full((N, N), np.inf)
        s = self.cell(start[0], start[1])
        first = min(((abs(zz - start[2]) + CELL * math.hypot(c[0] - s[0], c[1] - s[1]), c, zz) for c in layers
                     if abs(c[0] - s[0]) < 12 and abs(c[1] - s[1]) < 12 for zz in layers[c]), default=None)
        self.ok = first is not None
        if not self.ok:
            return
        heap = [(0.0, first[1], first[2])]
        while heap:
            d, c, zz = heapq.heappop(heap)
            if self.walk[c] <= d:
                continue
            self.walk[c], self.z[c] = d, zz
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = (c[0] + di, c[1] + dj)
                if n in layers and self.walk[n] == np.inf:
                    z2 = min(layers[n], key=lambda q: abs(q - zz))
                    if abs(z2 - zz) < 0.5:
                        heapq.heappush(heap, (d + CELL * math.hypot(di, dj), n, z2))
        self.free = np.isfinite(self.z)
        self.edge = distance(~self.free)                # yards to where the floor ends

    def cell(self, x, y):
        return int((x - self.ox) / CELL), int((y - self.oy) / CELL)

    def at(self, x, y):
        i, j = self.cell(x, y)
        return self.z[i, j] if 0 <= i < N and 0 <= j < N else np.nan


def distance(mask):
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(~mask) * CELL


def reachable(free, start):
    from scipy.ndimage import label
    l, _ = label(free, structure=np.ones((3, 3)))
    return l == l[start] if l[start] else np.zeros_like(free)


def footprint(floor, x, y, turn, hx, hy, grow=0.0):
    r = math.hypot(hx + grow, hy + grow)
    i0, j0 = floor.cell(x - r, y - r)
    i1, j1 = floor.cell(x + r, y + r)
    i, j = np.meshgrid(np.arange(max(i0, 0), min(i1, N - 1) + 1), np.arange(max(j0, 0), min(j1, N - 1) + 1), indexing='ij')
    dx, dy = floor.ox + (i + .5) * CELL - x, floor.oy + (j + .5) * CELL - y
    u, v = dx * math.cos(turn) + dy * math.sin(turn), -dx * math.sin(turn) + dy * math.cos(turn)
    ok = (np.abs(u) <= hx + grow) & (np.abs(v) <= hy + grow)
    return i[ok], j[ok]


def place(floor, layout, x, y, face, slack):
    """the pieces with their heights, or None where one hangs over an edge"""
    out = []
    for kind, u, v, turn in layout:
        px = x + u * math.cos(face) - v * math.sin(face)
        py = y + u * math.sin(face) + v * math.cos(face)
        p = PIECES.get(kind, dict(hx=0.6, hy=0.6))
        i, j = footprint(floor, px, py, face + turn, p['hx'] - slack, p['hy'] - slack)
        if len(i) == 0 or not floor.free[i, j].all():
            return None
        zs = floor.z[i, j]
        if zs.max() - zs.min() > LEVEL[kind] * (1 + 3 * slack):
            return None
        out.append((kind, px, py, float(zs.min() * .5 + zs.mean() * .5) if kind != 'goblin' else float(floor.at(px, py)), (face + turn) % (2 * math.pi)))
    return out


def plan(floor, start, away, exits, room):
    best = None                                         # room: half the way that must stay open beside the camp
    s = floor.cell(*start[:2])
    si = np.argwhere(floor.free)
    s = tuple(si[np.argmin(((si - s) ** 2).sum(1))])
    roomy = floor.edge > room
    if not roomy[s]:
        ri = np.argwhere(roomy)
        s = tuple(ri[np.argmin(((ri - s) ** 2).sum(1))])
    before = reachable(roomy, s)
    far = before & (floor.walk > min(26, np.nanpercentile(floor.walk[before], 80)))
    walls = np.argwhere(floor.free & (floor.edge < 0.45) & (floor.walk > 3) & (floor.walk < 36))
    rng = np.random.default_rng(1)
    rng.shuffle(walls)
    for slack in (0.0, 0.25, 0.4):
        for rank, (name, deep, layout) in enumerate(LAYOUTS):
            if best and rank == 3 and best[0] < 21:
                break
            for c in walls[:900]:
                x, y = floor.ox + (c[0] + .5) * CELL, floor.oy + (c[1] + .5) * CELL
                for face in np.arange(0, 2 * math.pi, math.pi / 12):
                    # the wall is behind: open floor in front
                    fx, fy = x + (deep + 1.8) * math.cos(face), y + (deep + 1.8) * math.sin(face)
                    if not np.isfinite(floor.at(fx, fy)):
                        continue
                    pieces = place(floor, layout, x, y, face, slack)
                    if not pieces:
                        continue
                    g = next(p for p in pieces if p[0] == 'goblin')
                    if any(math.dist(g[1:3], e[:2]) < e[2] and abs(g[3] - e[3]) < 12 for e in away):
                        continue
                    if any(math.dist(p[1:3], e[:2]) < 5.5 for p in pieces for e in exits):
                        continue
                    taken = np.zeros((N, N), bool)
                    for kind, px, py, pz, turn in pieces:
                        p = PIECES.get(kind, dict(hx=0.5, hy=0.5))
                        i, j = footprint(floor, px, py, turn, p['hx'], p['hy'], room)
                        taken[i, j] = True
                    if taken[s] or math.dist(g[1:3], start[:2]) < 4.0:
                        continue
                    walk = floor.walk[floor.cell(g[1], g[2])]
                    score = walk + rank * 5 + slack * 20 - 0.4 * min(4, floor.edge[floor.cell(fx, fy)] * 1.5)
                    # he looks at who comes in
                    look = math.atan2(start[1] - g[2], start[0] - g[1])
                    score += 3 * abs((look - face + math.pi) % (2 * math.pi) - math.pi)
                    # and stands ahead of him, not behind his back by the way out
                    score += 1.5 * max(0.0, -4 - (g[1] - start[0]) * math.cos(start[3]) - (g[2] - start[1]) * math.sin(start[3]))
                    if best and score >= best[0]:
                        continue
                    if not (reachable(roomy & ~taken, s) | ~far | taken).all():
                        continue
                    best = (score, name, slack, pieces)
        if best and best[0] < 21:                       # near the beginning: else a more uneven corner may be nearer
            return best
    return best


def rows(sock, db, sql):
    t = subprocess.run(['mariadb', '-S', sock, db, '-N', '-B', '-e', sql], capture_output=True, text=True, check=True).stdout
    return [l.split('\t') for l in t.splitlines()]


if __name__ == '__main__':
    tiles, area_triggers, sock, db = sys.argv[1:5]
    pictures = sys.argv[5] if len(sys.argv) > 5 else None
    d = open(area_triggers, 'rb').read()
    count, _, size, _ = struct.unpack_from('<4I', d, 4)
    ways = {int(r[0]) for r in rows(sock, db, 'select id from areatrigger_teleport')}
    triggers = [struct.unpack_from('<I3f', d, 24 + i * size) for i in range(count) if struct.unpack_from('<I', d, 20 + i * size)[0] in ways]
    spots = [s for s in json.load(open(os.path.join(CONTENT, 'dungeon_vendors.json'))) if s['spot'] == 'entrance']
    only = os.environ.get('ONLY')
    out = []
    for s in spots:
        if only and only not in s['dungeon']:
            continue
        start = (s['x'], s['y'], s['z'], s['o'])
        names = {'%03d%02d%02d.mmtile' % (s['map'], int(32 - (s['x'] + a) / 533.33333), int(32 - (s['y'] + b) / 533.33333)) for a in (-45, 0, 45) for b in (-45, 0, 45)}
        tris = np.concatenate([tile_triangles(os.path.join(tiles, n)) for n in sorted(names) if os.path.exists(os.path.join(tiles, n))])
        exits = [t[1:3] for t in triggers if t[0] == s['map'] and math.dist(t[1:4], start[:3]) < 45]
        floor = Floor(tris, start, exits)
        if not floor.ok:
            print(s['dungeon'], 'NO FLOOR')
            continue
        # enemies: out of their sight; friends and small animals only a few steps
        away = [(float(r[0]), float(r[1]), 26.0 if int(r[3]) else 3.0, float(r[2])) for r in rows(sock, db,
                "select c.position_x,c.position_y,c.position_z, t.CreatureType<>8 and t.Faction not in (35) and (t.UnitFlags & 0x100)=0 and t.NpcFlags=0 "
                "from creature c join creature_template t on t.entry=c.id where c.map=%d and c.id<>190650 and abs(c.position_x-%f)<70 and abs(c.position_y-%f)<70" % (s['map'], s['x'], s['y']))]
        # an enemy behind a wall or on another floor sees nothing
        for k, a in enumerate(away):
            z = floor.at(a[0], a[1])
            if a[2] > 20 and (not np.isfinite(z) or abs(z - a[3]) > 4):
                away[k] = (a[0], a[1], 7.0, a[3])
        exits.append((s['x'] - 5 * math.cos(s['o']), s['y'] - 5 * math.sin(s['o'])))
        best = None
        for sight in (26.0, 18.0, 13.0):
            seen = [(a[0], a[1], min(a[2], sight), a[3]) for a in away]
            best = best or next(filter(None, (plan(floor, start, seen, exits, room) for room in (1.3, 1.0, 0.7))), None)
        area = floor.free.sum() * CELL * CELL
        if not best:
            near = min((math.dist(a[:2], start[:2]) for a in away if a[2] > 20), default=99)
            print('%-28s NO PLACE  floor %d sq yd, nearest enemy %.0f' % (s['dungeon'], area, near))
        else:
            g = next(p for p in best[3] if p[0] == 'goblin')
            print('%-28s %-8s slack %.2f  walk %4.1f  score %.1f' % (s['dungeon'], best[1], best[2], floor.walk[floor.cell(g[1], g[2])], best[0]), flush=True)
            out.append(dict(dungeon=s['dungeon'], map=s['map'], layout=best[1],
                            pieces=[dict(kind=k, x=round(x, 2), y=round(y, 2), z=round(z, 2), o=round(o, 3)) for k, x, y, z, o in best[3]]))
        if pictures:
            import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
            from matplotlib.patches import Polygon
            fig, ax = plt.subplots(figsize=(6, 6))
            ax.imshow(np.where(floor.free, floor.z, np.nan).T, origin='lower', extent=(floor.ox, floor.ox + 2 * REACH, floor.oy, floor.oy + 2 * REACH), cmap='terrain')
            ax.plot(*start[:2], 'b*', ms=12); ax.arrow(start[0], start[1], 3 * math.cos(s['o']), 3 * math.sin(s['o']), color='b', head_width=1)
            for a in away:
                if abs(a[3] - start[2]) < 25: ax.plot(a[0], a[1], 'r.' if a[2] > 20 else 'g.')
            for e in exits: ax.plot(*e, 'mx')
            for k, x, y, z, o in (best[3] if best else []):
                p = PIECES.get(k, dict(hx=.5, hy=.5)); c, q = math.cos(o), math.sin(o)
                ax.add_patch(Polygon([(x + u * c - v * q, y + u * q + v * c) for u, v in ((p['hx'], p['hy']), (p['hx'], -p['hy']), (-p['hx'], -p['hy']), (-p['hx'], p['hy']))],
                                     fc={'forge': 'k', 'anvil': 'gray', 'bonfire': 'orange', 'goblin': 'lime'}.get(k, 'brown'), ec='k'))
            ax.set_xlim(floor.ox, floor.ox + 2 * REACH); ax.set_ylim(floor.oy, floor.oy + 2 * REACH); ax.set_title(s['dungeon'])
            fig.savefig(os.path.join(pictures, s['dungeon'].replace(' ', '_').replace("'", '') + '.png'), dpi=60); plt.close(fig)
    if not only:
        json.dump(out, open(os.path.join(CONTENT, 'goblin_camps.json'), 'w'), indent=1)
    print(len(out), 'camps')
