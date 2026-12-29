#!/usr/bin/env python3
"""Where the 16 card players sit (user, 2026-12-27: a table, two chairs across, the player on one; no enemy near enough to attack
during a game). For each entry of content/card_players.json it looks at the server's walkable floor (data/mmaps) around the
place, finds level ground for the table that can be walked to, near a wall or a tree, where the fewest enemies come within QUIET
yards (their wandering and their patrols counted), and lists those few to take out. Never a named or rare one, nor the last of a kind.
Writes content/card_tables.json. AFTERWARDS run true_floor.py: the path files' heights are too rough for furniture. plan_card_tables.py <mmaps folder> <vmaps folder> <FactionTemplate.dbc> <socket> <db> [picture]"""
import collections, json, math, os, struct, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import plan_goblin_camps as P, vmap_things
P.CELL, P.REACH = .5, 76.0; P.N = int(2 * P.REACH / P.CELL)
QUIET, HX, HY = 36.0, 2.35, 1.35                            # yards without enemies; half the table's place, along the chairs and across
T, V, FT, SOCK, DB = sys.argv[1:6]; C = os.path.join(H, '..', 'content')
rows = lambda q: P.rows(SOCK, DB, q)
d = open(FT, 'rb').read(); n, nf, rs, _ = struct.unpack('<4I', d[4:20]); F = {}
for i in range(n): v = struct.unpack_from('<%dI' % nf, d, 20 + i * rs); F[v[0]] = v
def hostile(f):                                             # attacks a human of the Alliance on sight
    v = F.get(f)
    return bool(v) and 1 not in v[10:14] and 72 not in v[10:14] and not v[4] & 3 and (1 in v[6:10] or 72 in v[6:10] or bool(v[5] & 3))
def water(path):                                            # the tops of lakes and seas (area 9) in a tile
    b = open(path, 'rb').read(); h = struct.unpack_from('<3i2iI8i', b, 20); v = np.frombuffer(b, '<f4', h[7] * 3, 120).reshape(-1, 3); r = []
    for i in range(h[6]):
        q = struct.unpack_from('<I6H6HHBB', b, 120 + h[7] * 12 + i * 32)
        if q[15] & 63 == 9: r += [[v[q[1]], v[q[k]], v[q[k + 1]]] for k in range(2, q[14])]
    return np.array(r, float).reshape(-1, 3, 3)[:, :, [2, 0, 1]]
def wet(w, x, y, z):
    if not len(w): return False
    a, b, c = w[:, 0], w[:, 1], w[:, 2]; s = lambda p, q: (q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0])
    u = np.stack([s(a, b), s(b, c), s(c, a)]); k = ((u >= -.01).all(0) | (u <= .01).all(0)) & (w[:, :, 2].max(1) > z + .05) & (w[:, :, 2].min(1) < z + 60)
    return bool(k.any())
small = {m: [t for t in vmap_things.things(V, m) if max(t['hi'][0] - t['lo'][0], t['hi'][1] - t['lo'][1]) < 7 and t['hi'][0] > t['lo'][0]] for m in (0, 1)}
out = []; pics = []
for p in json.load(open(os.path.join(C, 'card_players.json'))):
    m, ax, ay = p['map'], p['x'], p['y']; R = 150
    paths = collections.defaultdict(list)
    for g, x, y in rows(f"select Id,PositionX,PositionY from creature_movement where Id in (select guid from creature where map={m} and abs(position_x-{ax})<450 and abs(position_y-{ay})<450)"): paths[int(g)].append((float(x), float(y)))
    for e, x, y in rows(f"select c.guid,t.PositionX,t.PositionY from creature_movement_template t join creature c on c.id=t.Entry where c.map={m} and abs(c.position_x-{ax})<450 and abs(c.position_y-{ay})<450"): paths[int(e)].append((float(x), float(y)))
    near = rows(f"select c.guid,c.id,t.Name,c.position_x,c.position_y,c.position_z,c.spawndist,c.MovementType,t.Faction,t.Rank,t.CreatureType,t.NpcFlags,t.UnitFlags,(select count(*) from creature k where k.id=c.id),ifnull((select 1 from pool_creature pc where pc.guid=c.guid limit 1),0) from creature c join creature_template t on t.Entry=c.id where c.map={m} and abs(c.position_x-{ax})<450 and abs(c.position_y-{ay})<450")
    foes, folk = [], []
    for g, e, nm, x, y, z, sd, mt, fa, rk, ct, nf_, uf, cnt, pool in near:
        pos = (float(x), float(y), float(z))
        if hostile(int(fa)) and ct != '8' and not int(uf) & 0x302: foes.append(dict(guid=int(g), entry=int(e), name=nm, pos=pos, wander=float(sd) if mt == '1' else 0., path=paths.get(int(g), []) if mt in '23' else [], fixed=int(rk) in (2, 3, 4) or int(cnt) < 4, elite=rk == '1'))
        elif abs(pos[0] - ax) < R and abs(pos[1] - ay) < R: folk.append(pos)
    things = [(float(x), float(y)) for x, y in rows(f"select position_x,position_y from gameobject where map={m} and abs(position_x-{ax})<{R} and abs(position_y-{ay})<{R}")]
    names = {'%03d%02d%02d.mmtile' % (m, int(32 - (ax + a) / 533.33333), int(32 - (ay + b) / 533.33333)) for a in (-75, 0, 75) for b in (-75, 0, 75)}
    tris = np.concatenate([P.tile_triangles(os.path.join(T, q)) for q in sorted(names) if os.path.exists(os.path.join(T, q))])
    lake = np.concatenate([water(os.path.join(T, q)) for q in sorted(names) if os.path.exists(os.path.join(T, q))])
    starts = sorted([(math.dist(q[:2], (ax, ay)), q) for q in [f['pos'] for f in foes] + folk + ([(ax, ay, p['z'])] if 'z' in p else [])]); floor = None
    if 'z' in p: starts = [(0, tuple(p.get('start', (ax, ay, p['z']))))]
    if not starts or starts[0][0] > 60:                     # nobody stands there: any floor in the middle
        k = np.argsort(np.linalg.norm(tris[:, :, :2].mean(1) - (ax, ay), axis=1))[:40]; starts = [(0, tuple(tris[i].mean(0))) for i in k] + starts
    for _, q in starts[:12]:
        f = P.Floor(tris, (*q, 0)); 
        if f.ok and (floor is None or f.free.sum() > floor.free.sum() * 1.3): floor = f
        if floor is not None and floor.free.sum() * P.CELL ** 2 > 7000: break
    lids = [t for t in small[m] if abs(t['pos'][0] - ax) < 90 and abs(t['pos'][1] - ay) < 90]
    fl = floor; cells = np.argwhere(fl.free & (fl.edge > 1.6)); rng = np.random.default_rng(3); rng.shuffle(cells); best = None
    zmax = p.get('reach', 70); cand = []
    for c in cells[:6000]:
        x, y = fl.ox + (c[0] + .5) * P.CELL, fl.oy + (c[1] + .5) * P.CELL; z = fl.z[tuple(c)]; far = math.dist((x, y), (ax, ay))
        if far > zmax or max(abs(x - fl.ox - P.REACH), abs(y - fl.oy - P.REACH)) > P.REACH - 6 or ('z' in p and 'anyz' not in p and abs(z - p['z']) > 4): continue
        if 'away' in p and math.dist((x, y), p['away'][:2]) < p['away'][2] or any(wet(lake, x + a, y + b, z) for a in (-5, 0, 5) for b in (-5, 0, 5)): continue
        if any(math.dist((x, y), q) < 4.5 for q in things) or any(math.dist((x, y), q[:2]) < 6 and abs(q[2] - z) < 6 for q in folk): continue
        i, j = P.footprint(fl, x, y, 0, 1.6, 1.6)
        if not fl.free[i, j].all() or np.ptp(fl.z[i, j]) > .5: continue
        if any(max(t['lo'][0] - x, x - t['hi'][0]) < 2 and max(t['lo'][1] - y, y - t['hi'][1]) < 2 and t['lo'][2] < z + 3 and t['hi'][2] > z - .5 for t in lids): continue
        gone, bad, named = [], 0, False
        for f in foes:
            pts = [f['pos'][:2]] + f['path']; r = min(math.dist((x, y), q) for q in pts) - f['wander']
            if r < QUIET and (abs(f['pos'][2] - z) < 18 or f['path']):
                if f['fixed']: named = True; break          # never a named or rare one
                bad += bool(f['path']) + f['elite']; gone.append(f)
        if named: continue
        e = fl.edge[tuple(c)]; cand.append((2 * bad + 1.1 * len(gone) + .02 * far + .5 * max(0, e - 4) ** .7 + 3 * np.ptp(fl.z[i, j]), x, y, z, gone, bad))
    cand.sort(key=lambda q: q[0])
    for sc, x, y, z, gone, bad in cand[:400]:
        for a in np.arange(0, math.pi, math.pi / 12):
            i, j = P.footprint(fl, x, y, a, HX, HY)
            if not fl.free[i, j].all(): continue
            u = np.ptp(fl.z[i, j])
            if u > .42: continue
            s = sc + 5 * u
            if best is None or s < best[0]: best = (s, x, y, z, a, u, gone, bad)
        if best and sc > best[0]: break
    if not best: print(p['name'], 'NO PLACE', len(cand), fl.free.sum() * P.CELL ** 2); continue
    s, x, y, z, a, u, gone, bad = best
    # the free chair on the side with more room
    room = [fl.edge[fl.cell(x + k * 2.6 * math.cos(a), y + k * 2.6 * math.sin(a))] if np.isfinite(fl.at(x + k * 2.6 * math.cos(a), y + k * 2.6 * math.sin(a))) else 0 for k in (1, -1)]
    if room[1] > room[0]: a += math.pi                      # a points from the table to the free chair
    at = lambda q, t=0: (x + q * math.cos(a) - t * math.sin(a), y + q * math.sin(a) + t * math.cos(a)); h = lambda q: round(float(np.nanmean(fl.z[P.footprint(fl, *q, a, .5, .5)])), 2)
    left = min((min(math.dist((x, y), q) for q in [f['pos'][:2]] + f['path']) - f['wander'] for f in foes if f not in gone and abs(f['pos'][2] - z) < 40), default=999)
    P1, C0, C1 = at(0), at(-1.17), at(1.17)
    out.append(dict(kind=p['kind'], rank=p['rank'], map=m, x=round(x, 2), y=round(y, 2), z=h(P1), o=round(a % (2 * math.pi), 3), player=[round(C0[0], 2), round(C0[1], 2), h(C0)], free=[round(C1[0], 2), round(C1[1], 2), h(C1)],
                    remove=[dict(guid=f['guid'], entry=f['entry'], name=f['name'], x=round(f['pos'][0], 1), y=round(f['pos'][1], 1)) for f in gone]))
    print('%-16s %-19s %3.0f yd from the middle, uneven %.2f, wall %.1f, next enemy %3.0f yd, bad %d, take out %d: %s' % (p['name'], p['zone'], math.dist((x, y), (ax, ay)), u, fl.edge[fl.cell(x, y)], left, bad, len(gone), dict(collections.Counter(f['name'] for f in gone))), flush=True)
    pics.append((p, fl, x, y, a, foes, gone))
json.dump(out, open(os.path.join(C, 'card_tables.json'), 'w'), indent=1); print(len(out), 'tables,', sum(len(o['remove']) for o in out), 'enemies out')
if len(sys.argv) > 6:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax_ = plt.subplots(4, 4, figsize=(20, 20))
    for q, (p, fl, x, y, a, foes, gone) in zip(ax_.flat, pics):
        q.imshow(np.where(fl.free, fl.z, np.nan).T, origin='lower', extent=(fl.ox, fl.ox + 2 * P.REACH, fl.oy, fl.oy + 2 * P.REACH), cmap='terrain'); q.set_title(p['name'] + ', ' + p['zone'])
        for f in foes: q.plot(*f['pos'][:2], 'kx' if f in gone else 'r.'); f['path'] and q.plot(*zip(*f['path']), 'r-', lw=.5)
        q.plot(x, y, 'm*', ms=14); q.add_patch(plt.Circle((x, y), QUIET, fill=False, color='m')); q.set_xlim(fl.ox, fl.ox + 2 * P.REACH); q.set_ylim(fl.oy, fl.oy + 2 * P.REACH)
    plt.tight_layout(); plt.savefig(sys.argv[6], dpi=45)
