"""Valemont Manor extras (2026-12-10), on top of manor_v2.py's output, in the four manor ADTs:
  - no ground clutter (grass tufts, weeds) under the manor: the MCNK noEffectDoodad bit (header 0x50..0x57, one bit a
    cell) on every cell the buildings cover (WMO groups 0-6), so the floors stay clean - the client's own road mask;
  - the three Duskwood trees that grew into the rooms (trunk or crown inside the walls) go, recorded in removed/;
  - Duskwood lampposts along the drive (in pairs) and the road (alternating sides), arms over the road;
  - Duskwood trees along the road, off its shoulders, never in water or on another doodad;
  - the storage room under Neli's wing furnished: barrels, crates, kegs and grain sacks along its walls.
python3 manor_extras.py <dir: manor_v2 output, edited in place>"""
import sys, os, json, math, struct, random, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import entrance as E, elevation as EL, wmo_geom as G
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import shapely
CX, CY, C = E.CX, E.CY, E.C
CELL = E.CHUNK / 8.0
UID0 = 0x56A1F000                                   # the extras' uniqueIds, inside the manor's range
TREES_INSIDE = (0x56A10188, 0x56A10183, 0x56A10195)  # DuskwoodTree06, SpookyTree02, TreeCanopy01: 47/31/21% inside rooms
HALL_FURNITURE = (0x56A101AC, 0x56A101AD, 0x56A101AE, 0x56A101AF,   # the hall's four Stormwind planter boxes
                  0x56A101B0, 0x56A101B1)                           # and its two Stormwind benches (user, 2026-12-10)
REMOVE = dict([(u, "grew into the manor's rooms (2026-12-10)") for u in TREES_INSIDE]
              + [(u, 'hall planters and benches, taken out at the user\'s request (2026-12-10)') for u in HALL_FURNITURE])
LAMP = 'World\\Generic\\Human\\Passive Doodads\\LampPosts\\DuskwoodLamppost.mdx'
LAMP_SCALE = 1.4
TREES = ['World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTree06.mdx',
         'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTree07.mdx',
         'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodSpookyTree01.mdx',
         'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodSpookyTree02.mdx',
         'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTreeCanopy01.mdx']
CRATE = 'World\\Generic\\Human\\Passive Doodads\\Crates\\StormwindCrate01.mdx'
GRAIN = 'World\\Generic\\Human\\Passive Doodads\\Crates\\GrainCrate01.mdx'
KEG = 'World\\Generic\\Human\\Passive Doodads\\BeerKegs\\BeerKeg02.mdx'
SACK = 'World\\Generic\\Human\\Passive Doodads\\Sacks\\PlaguedGrainSack01.mdx'
KBARREL = 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Barrel\\KarazahnBarrel02.mdx'
KCRATE = 'World\\Azeroth\\Karazahn\\PassiveDoodads\\Crates\\KarazahnCrate01.mdx'

def tile_of(X, Y):
    """the ADT (tx, ty) holding world point X, Y"""
    return int(32 - Y / E.T), int(32 - X / E.T)

def footprint(wdir):
    polys = []
    for gi in range(7):
        g = G.Group(os.path.join(wdir, 'ValemontManor_%03d.wmo' % gi)); P, M = g.faces()
        for t, f in zip(P, g.movi):
            if len(set(f)) < 3: continue
            pg = Polygon(t[:, :2])
            if pg.area > 1e-3: polys.append(pg.buffer(0.2))
    return unary_union(polys).buffer(0.5).buffer(-0.5)

def shore_wall(wdir):
    g = G.Group(os.path.join(wdir, 'ValemontManor_007.wmo')); P, M = g.faces()
    return unary_union([Polygon(t[:, :2]).buffer(0.3) for t, f in zip(P, g.movi) if len(set(f)) == 3 and Polygon(t[:, :2]).area > 1e-3]
                       + [shapely.LineString(t[:, :2]).buffer(0.3) for t, f in zip(P, g.movi) if len(set(f)) == 3])

def model_radius(path):
    import m2x
    stem = path.split('\\')[-1].rsplit('.', 1)[0]
    f = '/tmp/door/x_%s.npz' % stem
    if not os.path.exists(f): m2x.extract(m2x.find(stem), f)
    V = np.load(f)['V']; return float(np.linalg.norm(V[:, :2], axis=1).max())

# ------------------------------------------------------------------ placements
def lamp_yaw(toward):
    """the lamppost's arm is its model +Y: world yaw that turns +Y onto `toward` (X, Y)"""
    return math.atan2(-toward[0], toward[1])

def plan(R, ter, foot, wall, existing):
    """every new doodad: (model, X, Y, Z, yaw, scale)"""
    out = []
    rng = random.Random(1849)
    near_wall = wall.buffer(2.0)
    # the drive: pairs of lamps every 28 yd from the door's apron to the bridge, 8 yd off the centre line
    for dx in (55.0, 83.0, 111.0, 139.0):
        for side in (1, -1):
            X, Y = CX - dx, CY + side * 8.0
            if near_wall.contains(Point(X - CX, Y - CY)) or foot.buffer(2.0).contains(Point(X - CX, Y - CY)): continue
            out.append((LAMP, X, Y, float(ter.h(X, Y)[0]) - 0.05, lamp_yaw((0.0, -side)), LAMP_SCALE))
    # the road: alternating sides every 30 yd, from the bridge's island end to 30 yd short of the main road
    road = R['road']; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(road, axis=0), axis=1))]
    side = 1
    for a in np.arange(6.0, L[-1] - 30.0, 30.0):
        k = min(np.searchsorted(L, a), len(road) - 2); t = road[k + 1] - road[k]; t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
        p = np.array([np.interp(a, L, road[:, 0]), np.interp(a, L, road[:, 1])]) + n * side * 8.5
        if float(ter.w(p[0], p[1])[0]) > float(ter.h(p[0], p[1])[0]) - 0.3: side = -side; continue
        out.append((LAMP, p[0], p[1], float(ter.h(p[0], p[1])[0]) - 0.05, lamp_yaw(-n * side), LAMP_SCALE))
        side = -side
    # trees off the road's shoulders: staggered, 15-20 yd out, on dry ground, clear of everything else
    taken = [(x, y, r) for x, y, r in existing]
    for a in np.arange(12.0, L[-1] - 25.0, 26.0):
        for side in (1, -1):
            aa = a + (13.0 if side < 0 else 0.0) + rng.uniform(-4, 4)
            k = min(np.searchsorted(L, aa), len(road) - 2); t = road[k + 1] - road[k]; t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
            p = np.array([np.interp(aa, L, road[:, 0]), np.interp(aa, L, road[:, 1])]) + n * side * rng.uniform(15.0, 20.0)
            d_road, _ = E.nearest_on(R['road'], R['zroad'], p[0], p[1]); d_drive, _ = E.nearest_on(R['island'], R['zisland'], p[0], p[1])
            if float(d_road) < 12.0 or float(d_drive) < 14.0: continue
            ring = [p + 3.0 * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)] + [p]
            if any(float(ter.w(x, y)[0]) > float(ter.h(x, y)[0]) - 0.5 for x, y in ring): continue
            if any(math.hypot(p[0] - x, p[1] - y) < max(8.0, r) for x, y, r in taken): continue
            if foot.buffer(10.0).contains(Point(p[0] - CX, p[1] - CY)) or wall.buffer(6.0).contains(Point(p[0] - CX, p[1] - CY)): continue
            m = rng.choice(TREES); s = rng.uniform(0.24, 0.33)
            out.append((m, p[0], p[1], float(ter.h(p[0], p[1])[0]) - 0.2, rng.uniform(-math.pi, math.pi), s))
            taken.append((p[0], p[1], 12.0))
    return out

def storage_items(room):
    """the storage room's contents, local manor coords: (model, x, y, z, yaw deg, scale)"""
    z = room['floor']
    items = [
        # west wall: a row of Karazhan barrels, a second row stacked on the middle two
        (KBARREL, -16.3, -93.6, z, 0, 1.0), (KBARREL, -16.3, -91.2, z, 0, 1.0), (KBARREL, -16.3, -88.8, z, 0, 1.0),
        (KBARREL, -16.3, -86.4, z, 0, 1.0), (KBARREL, -16.3, -92.4, z + 1.0, 0, 1.0), (KBARREL, -16.3, -90.0, z + 1.0, 0, 1.0),
        # south-west: Stormwind crates, two and one on top, a grain crate beside them
        (CRATE, -12.4, -94.0, z, 5, 1.0), (CRATE, -11.0, -94.0, z, -4, 1.0), (CRATE, -11.7, -94.0, z + 1.24, 12, 1.0),
        (GRAIN, -9.2, -94.1, z, 0, 1.0),
        # kegs along the south wall
        (KEG, -4.9, -95.0, z, 0, 1.0), (KEG, -3.4, -95.1, z, 20, 1.0), (KEG, -4.1, -93.8, z, 45, 1.0),
        # grain sacks in a heap by the north wall
        (SACK, -3.5, -84.0, z, 10, 1.2), (SACK, -2.7, -84.4, z, 70, 1.2), (SACK, -4.3, -84.5, z, 130, 1.2),
        (SACK, -3.5, -84.3, z + 0.3, 40, 1.2),
        # east end, past the doorway and clear of the stair: Karazhan crates stacked, a Stormwind crate, a grain crate
        (KCRATE, 18.3, -95.4, z, 0, 1.1), (KCRATE, 18.3, -94.2, z, 8, 1.1), (KCRATE, 18.3, -94.8, z + 1.05, -6, 1.1),
        (CRATE, 16.8, -95.2, z, 15, 1.0), (GRAIN, 18.3, -91.0, z, 90, 1.0),
    ]
    return items

# ------------------------------------------------------------------ ADT writing
def edit_tile(path, adds, remove_uids, foot, records):
    b = open(path, 'rb').read(); top = E.top_chunks(b); get = lambda t: next(p for tg, p in top if tg == t)
    mmdx = bytearray(get('MMDX')); mmid = list(struct.unpack('<%dI' % (len(get('MMID')) // 4), get('MMID')))
    names = {o: mmdx[o:mmdx.index(b'\0', o)].decode('latin1') for o in mmid}
    mddf = get('MDDF'); D = [list(struct.unpack_from('<II3f3fHH', mddf, i * 36)) for i in range(len(mddf) // 36)]
    keep = []
    for d in D:
        gone = d[1] in remove_uids
        if gone:
            records.append(dict(model=names[mmid[d[0]]], position=[C - d[4], C - d[2], d[3]], rotation=d[5:8], scale=d[8] / 1024.0,
                                uid=d[1], why=remove_uids[d[1]]))
        keep.append(not gone)
    remap = {i: k for k, i in enumerate([i for i in range(len(D)) if keep[i]])}; D2 = [D[i] for i in range(len(D)) if keep[i]]
    def name_index(model):
        for k, o in enumerate(mmid):
            if names[o].lower() == model.lower(): return k
        o = len(mmdx); mmdx.extend(model.encode('latin1') + b'\0'); mmid.append(o); names[o] = model; return len(mmid) - 1
    new = []                                                   # (MDDF index, X, Y, radius)
    for uid, (model, X, Y, Z, yaw, s) in adds:
        D2.append([name_index(model), uid, C - Y, Z, C - X, 0.0, (math.degrees(yaw) + 180.0) % 360.0, 0.0, max(1, int(round(s * 1024))), 0])
        new.append((len(D2) - 1, X, Y, min(model_radius(model) * s, 20.0)))
    out_m = []; masked = 0
    for tg, p in top:
        if tg != 'MCNK': continue
        ch = E.Chunk(E.chunk_bytes('MCNK', p))
        dr, wr = ch.refs(); dr = [remap[i] for i in dr if i in remap]
        for idx, X, Y, r in new:
            if ch.wx - E.CHUNK - r < X < ch.wx + r and ch.wy - E.CHUNK - r < Y < ch.wy + r: dr.append(idx)
        ch.set_refs(dr, wr)
        # no clutter on cells the manor covers
        bits = bytearray(ch.hdr[0x50:0x58])
        for row in range(8):
            for col in range(8):
                X0 = ch.wx - row * CELL - CX; Y0 = ch.wy - col * CELL - CY
                cell = box(X0 - CELL, Y0 - CELL, X0, Y0)
                if cell.intersects(foot) and cell.intersection(foot).area > 0.15 * CELL * CELL and not (bits[row] >> col) & 1:
                    bits[row] |= 1 << col; masked += 1
        ch.hdr[0x50:0x58] = bits
        out_m.append(ch.bytes())
    newtop = {'MMDX': bytes(mmdx), 'MMID': struct.pack('<%dI' % len(mmid), *mmid),
              'MDDF': b''.join(struct.pack('<II3f3fHH', *d) for d in D2)}
    out = bytearray(); pos = {}; mi = 0; mpos = []
    for tg, p in top:
        if tg == 'MCNK': mpos.append((len(out), len(out_m[mi]))); out += out_m[mi]; mi += 1; continue
        pos[tg] = len(out); out += E.chunk_bytes(tg, newtop.get(tg, p))
    mh = pos['MHDR'] + 8
    for k, tg in enumerate(['MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF']):
        struct.pack_into('<I', out, mh + 4 + 4 * k, pos[tg] - mh if tg in pos else 0)
    mc = pos['MCIN'] + 8
    for k, (o, n) in enumerate(mpos): struct.pack_into('<II', out, mc + 16 * k, o, n)
    open(path, 'wb').write(out)
    return len(D) + len(new) - len(D2), len(new), masked

def main(DIR):
    wdir = os.path.join(DIR, EL.DIRW)
    foot = footprint(wdir); wall = shore_wall(wdir)
    room = json.load(open(os.path.join(DIR, 'storage_room.json')))
    adt = lambda tx, ty: os.path.join(DIR, 'World', 'Maps', 'Azeroth', 'Azeroth_%d_%d.adt' % (tx, ty))
    ter = E.Terrain(open(adt(33, 49), 'rb').read())
    R = json.load(open(os.path.join(HERE, 'entrance_route.json'))); R = {k: np.array(v) for k, v in R.items()}
    # what already stands around the road: every doodad in the tile, with a clearance from its size
    b = open(adt(33, 49), 'rb').read(); top = E.top_chunks(b); mddf = next(p for t, p in top if t == 'MDDF')
    existing = [(C - struct.unpack_from('<f', mddf, i * 36 + 16)[0], C - struct.unpack_from('<f', mddf, i * 36 + 8)[0], 6.0)
                for i in range(len(mddf) // 36)]
    adds = plan(R, ter, foot, wall, existing)
    for (m, x, y, z, yaw, s) in storage_items(room):
        assert Polygon(room['parts'][-1]).buffer(-0.4).contains(Point(x, y)), (m, x, y)
        adds.append((m, x + CX, y + CY, z, math.radians(yaw), s))
    by_tile = {}
    for k, a in enumerate(adds):
        by_tile.setdefault(tile_of(a[1], a[2]), []).append((UID0 + k, a))
    records = []
    for tx, ty in EL.TILES:
        r = edit_tile(adt(tx, ty), by_tile.get((tx, ty), []), REMOVE, foot, records)
        print('  Azeroth_%d_%d: %d removed, %d new, %d clutter cells masked' % (tx, ty, r[0], r[1], r[2]))
    assert set(by_tile) <= set(EL.TILES), set(by_tile) - set(EL.TILES)
    lamps = sum(1 for a in adds if a[0] == LAMP); trees = sum(1 for a in adds if a[0] in TREES)
    print('extras: %d lamps, %d roadside trees, %d storage items; %d doodads removed from the rooms'
          % (lamps, trees, len(adds) - lamps - trees, len(records)))
    json.dump(dict(added=[dict(uid=UID0 + k, model=a[0], X=a[1], Y=a[2], Z=a[3], yaw=a[4], scale=a[5]) for k, a in enumerate(adds)],
                   removed=records), open(os.path.join(DIR, 'extras.json'), 'w'), indent=1)

if __name__ == '__main__':
    main(sys.argv[1])
