#!/usr/bin/env python3
"""Where the 16 hidden Darkmoon chests stand (user, 2026-12-29: Portals out in the world, Undead in dungeons, the low numbers easier; he does NOT
want to be told the places). content/card_chests.json gives each one a way in (start), an area (x, y, z, radius); this looks for level
floor there that can be walked (or swum) to and is seen from as little of the floor around as possible: a corner, a dead end, behind
a pillar. plan_card_chests.py <mmaps> <vmaps> <socket> <db> [picture] -> content/card_chest_places.json (then true_floor heights)."""
import json, math, os, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import plan_goblin_camps as P, true_floor as TF
P.CELL, P.REACH = .5, 90.; P.N = int(2 * P.REACH / P.CELL); T, V, SOCK, DB = sys.argv[1:5]; C = os.path.join(H, '..', 'content'); DATA = os.path.dirname(T.rstrip('/'))
ONLY = [a[5:] for a in sys.argv if a.startswith('only=')]; out, pics = [], []
def look(fl, i, j, rays=36, far=60):                        # how far one sees along the floor, in yards, each way
    z0 = fl.z[i, j]; r = []
    for a in np.arange(rays) * 2 * math.pi / rays:
        z = z0; d = 0
        while d < far:
            d += P.CELL; p, q = int(i + d / P.CELL * math.cos(a) + .5), int(j + d / P.CELL * math.sin(a) + .5)
            if not (0 <= p < fl.z.shape[0] and 0 <= q < fl.z.shape[1]) or not fl.free[p, q] or abs(fl.z[p, q] - z) > 1.2: break
            z = fl.z[p, q]
        r.append(d)
    return np.array(r)
for c in json.load(open(os.path.join(C, 'card_chests.json'))):
    if ONLY and c['card'] not in ONLY[0].split(','): continue
    if 'fixed' in c: x, y, z, o = c['fixed']; out.append(dict(card=c['card'], map=c['map'], x=x, y=y, z=round(float(TF.floor(DATA, c['map'], x, y, z, 1.5)), 2), o=o)); print(c['card'], 'as given', out[-1]); continue
    m, (sx, sy, sz), (ax, ay, az, R) = c['map'], c['start'], c['area']; names = {'%03d%02d%02d.mmtile' % (m, int(32 - (ax + a) / 533.33333), int(32 - (ay + b) / 533.33333)) for a in (-70, 0, 70) for b in (-70, 0, 70)}
    miss = [n for n in names if not os.path.exists(os.path.join(T, n))]; tris = np.concatenate([P.tile_triangles(os.path.join(T, n)) for n in sorted(names) if n not in miss]); fl = P.Floor(tris, (sx, sy, sz, 0))
    if not fl.ok: print(c['card'], 'no floor at the start', miss); continue
    folk = np.array([[float(q) for q in l.split('\t')] for l in subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '-e', f"select position_x,position_y,position_z from creature where map={m} and abs(position_x-{ax})<120 and abs(position_y-{ay})<120 union select position_x,position_y,position_z from gameobject where id not between 191601 and 191672 and map={m} and abs(position_x-{ax})<120 and abs(position_y-{ay})<120"], capture_output=True, text=True).stdout.splitlines()] or [[1e9] * 3])
    best = []
    for i, j in np.argwhere(fl.free & (fl.edge > .95) & (fl.edge < 2.2)):
        x, y, z = fl.ox + (i + .5) * P.CELL, fl.oy + (j + .5) * P.CELL, fl.z[i, j]
        if math.dist((x, y), (ax, ay)) > R or abs(z - az) > c.get('dz', 6) or (np.linalg.norm(folk - (x, y, z), axis=1) < c.get('clear', 5)).any(): continue
        a, b = P.footprint(fl, x, y, 0, .9, .9)
        if np.ptp(fl.z[a, b][np.isfinite(fl.z[a, b])]) > .45: continue
        r = look(fl, i, j); best.append(((r ** 2).sum() ** .5 + c.get('far', .0) * -math.dist((x, y), (sx, sy)), x, y, z, r))
    if not best: print(c['card'], 'NO PLACE; floor', round(fl.free.sum() * P.CELL ** 2), miss); continue
    best.sort(key=lambda q: q[0]); pick = []
    for q in best:
        if all(math.dist(q[1:3], w[1:3]) > 8 for w in pick): pick.append(q)
        if len(pick) == 5: break
    k = c.get('take', 0); s, x, y, z, r = pick[k]; n = len(r); a = np.arange(n) * 2 * math.pi / n; w = np.array([r[np.arange(t - 5, t + 6) % n].clip(0, 12).mean() for t in range(n)]); o = a[w.argmax()]
    print('%-16s floor %6d, sees %5.1f, open %4.1f yd ahead, %5.1f yd from the start %s' % (c['card'], fl.free.sum() * P.CELL ** 2, s, w.max(), math.dist((x, y), (sx, sy)), miss), [tuple(round(float(v), 1) for v in q[:4]) for q in pick])
    out.append(dict(card=c['card'], map=m, x=round(float(x), 2), y=round(float(y), 2), z=round(float(TF.floor(DATA, m, float(x), float(y), float(z))), 2), o=round(float(o), 3))); pics.append((c, fl, pick, k, o, folk))
if len(sys.argv) > 5 and 'only=' not in sys.argv[5]:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    n = len(pics); w = 4; fig, ax_ = plt.subplots(max(1, (n + w - 1) // w), w, figsize=(6 * w, 6 * ((n + w - 1) // w)), squeeze=False)
    for q, (c, fl, pick, k, o, folk) in zip(ax_.flat, pics):
        q.imshow(np.where(fl.free, fl.z, np.nan).T, origin='lower', extent=(fl.ox, fl.ox + 2 * P.REACH, fl.oy, fl.oy + 2 * P.REACH), cmap='terrain'); q.set_title('%s (%d)' % (c['card'], c['map'])); near = folk[abs(folk[:, 2] - pick[k][3]) < 15]; q.plot(near[:, 0], near[:, 1], 'r.', ms=3); q.plot(*c['start'][:2], 'b^')
        for i, p in enumerate(pick): q.plot(p[1], p[2], 'm*' if i == k else 'k*', ms=13); q.text(p[1], p[2], str(i))
        q.plot([pick[k][1], pick[k][1] + 8 * math.cos(o)], [pick[k][2], pick[k][2] + 8 * math.sin(o)], 'm-'); q.set_xlim(fl.ox, fl.ox + 2 * P.REACH); q.set_ylim(fl.oy, fl.oy + 2 * P.REACH)
    plt.tight_layout(); plt.savefig(sys.argv[5], dpi=45)
if not ONLY: json.dump(out, open(os.path.join(C, 'card_chest_places.json'), 'w'), indent=1)
