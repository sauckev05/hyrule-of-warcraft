"""Keep a record of everything taken away round Valemont Manor, so any of it can be put back or moved somewhere else.
Writes valemont/removed/:
  REMOVED.md                 readable list (what, where, why) and how to put things back
  removed_spawns.json        server spawns removed by zelda-sql/029 (creatures, game objects): every original DB row
  restore_removed_spawns.sql the SQL that puts them all back exactly as they were (not loaded automatically)
  removed_doodads.json       client doodads/WMOs taken out of the Elwynn tiles (by the manor build and by the entrance):
                             model, tile, world position, rotation, scale, unique id
    python3 build_removed_record.py <azeroth_solo.sql> <original ADT dir> <ADT dir before the entrance> <ADT dir after>
The ADT dirs hold Azeroth_33_48/34_48/33_49/34_49.adt (original = _download\\extract\\patch\\World\\Maps\\Azeroth)."""
import sys, os, re, json, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import entrance as E
OUT = os.path.join(HERE, 'removed')
SQL029 = os.path.join(os.path.dirname(HERE), 'zelda-sql', '029_valemont_entrance.sql')
TABLES = {  # table -> column holding the guid (first column in all of these)
    'creature': 'guid', 'creature_addon': 'guid', 'creature_movement': 'Id', 'creature_spawn_entry': 'guid', 'creature_linking': 'guid',
    'pool_creature': 'guid', 'game_event_creature': 'guid', 'gameobject': 'guid', 'gameobject_addon': 'guid', 'gameobject_spawn_entry': 'guid',
    'pool_gameobject': 'guid', 'game_event_gameobject': 'guid'}

def tuples(values):
    """split 'VALUES (..),(..);' into raw tuple strings, quotes respected"""
    out = []; i = 0; n = len(values)
    while i < n:
        if values[i] != '(': i += 1; continue
        j = i + 1; q = False
        while j < n:
            ch = values[j]
            if q:
                if ch == '\\': j += 2; continue
                if ch == "'":
                    if j + 1 < n and values[j + 1] == "'": j += 2; continue
                    q = False
            elif ch == "'": q = True
            elif ch == ')': break
            j += 1
        out.append(values[i + 1:j]); i = j + 1
    return out

def main(dump, orig_dir, before_dir, after_dir):
    os.makedirs(OUT, exist_ok=True)
    sql = open(SQL029).read()
    cg = set(int(x) for x in re.search(r"DELETE FROM `creature` WHERE `guid` IN \(([\d,]+)\)", sql).group(1).split(','))
    m = re.search(r"DELETE FROM `gameobject` WHERE `guid` IN \(([\d,]+)\)", sql); gg = set(int(x) for x in m.group(1).split(',')) if m else set()
    rows = {t: [] for t in TABLES}; names = {}; gnames = {}
    for line in open(dump, encoding='utf8', errors='replace'):
        mm = re.match(r"INSERT INTO `(\w+)` VALUES (.*)", line)
        if not mm: continue
        t = mm.group(1)
        if t == 'creature_template':
            for tp in re.finditer(r"\((\d+),'((?:[^'\\]|\\.|'')*)'", mm.group(2)): names[int(tp.group(1))] = tp.group(2)
            continue
        if t == 'gameobject_template':
            for tp in re.finditer(r"\((\d+),\d+,\d+,'((?:[^'\\]|\\.|'')*)'", mm.group(2)): gnames[int(tp.group(1))] = tp.group(2)
            continue
        if t not in TABLES: continue
        want = gg if t.startswith(('gameobject', 'pool_gameobject', 'game_event_gameobject')) else cg
        for tp in tuples(mm.group(2)):
            g = int(tp.split(',', 1)[0])
            if g in want: rows[t].append(tp)
    spawn_entry = {}
    for tp in rows['creature_spawn_entry']:
        g, e = map(int, tp.split(',')[:2]); spawn_entry.setdefault(g, []).append(e)
    items = []
    for tp in rows['creature']:
        f = tp.split(','); g, e = int(f[0]), int(f[1]); ents = [e] if e else spawn_entry.get(g, [])
        items.append(dict(type='creature', guid=g, entry=ents, name=' / '.join(names.get(x, '?') for x in ents), X=float(f[4]), Y=float(f[5]), Z=float(f[6]), o=float(f[7])))
    for tp in rows['gameobject']:
        f = tp.split(','); g, e = int(f[0]), int(f[1])
        items.append(dict(type='gameobject', guid=g, entry=[e], name=gnames.get(e, '?'), X=float(f[4]), Y=float(f[5]), Z=float(f[6]), o=float(f[7])))
    json.dump(dict(items=items, rows=rows), open(os.path.join(OUT, 'removed_spawns.json'), 'w'), indent=1)
    L = ['-- Puts back every spawn that zelda-sql/029_valemont_entrance.sql removed, exactly as it was in the world DB.',
         '-- Not loaded automatically: run it by hand, or copy the rows you want (change position_x/y/z to move one).']
    for t, rs in rows.items():
        if rs: L.append('INSERT IGNORE INTO `%s` VALUES\n%s;' % (t, ',\n'.join('(%s)' % r for r in rs)))
    open(os.path.join(OUT, 'restore_removed_spawns.sql'), 'w', newline='\n').write('\n'.join(L) + '\n')

    # ---- client doodads / WMOs ----
    def ents(path):
        b = open(path, 'rb').read(); top = dict(E.top_chunks(b))
        nm = dict(E.strtab(top['MMDX'])); mmid = struct.unpack('<%dI' % (len(top['MMID']) // 4), top['MMID'])
        wn = dict(E.strtab(top['MWMO'])); mwid = struct.unpack('<%dI' % (len(top['MWID']) // 4), top['MWID'])
        D = {}
        for i in range(len(top['MDDF']) // 36):
            d = struct.unpack_from('<II3f3fHH', top['MDDF'], i * 36)
            D[('m2', d[1])] = dict(kind='doodad (M2)', model=nm[mmid[d[0]]], uid=d[1], X=round(E.C - d[4], 2), Y=round(E.C - d[2], 2), Z=round(d[3], 2),
                                   rotation=[round(x, 2) for x in d[5:8]], scale=round(d[8] / 1024, 3), flags=d[9])
        for i in range(len(top['MODF']) // 64):
            w = struct.unpack_from('<II3f3f6fHHHH', top['MODF'], i * 64)
            D[('wmo', w[1])] = dict(kind='building (WMO)', model=wn[mwid[w[0]]], uid=w[1], X=round(E.C - w[4], 2), Y=round(E.C - w[2], 2), Z=round(w[3], 2),
                                    rotation=[round(x, 2) for x in w[5:8]], scale=1.0, flags=w[14], doodadSet=w[15], nameSet=w[16])
        return D
    rec = []; seen = set()
    for tx, ty in ((33, 48), (34, 48), (33, 49), (34, 49)):
        f = 'Azeroth_%d_%d.adt' % (tx, ty); A = ents(os.path.join(orig_dir, f)); Bf = ents(os.path.join(before_dir, f))
        Cf = ents(os.path.join(after_dir, f)) if os.path.exists(os.path.join(after_dir, f)) else Bf
        for k, v in A.items():
            if k not in Bf and k not in seen: seen.add(k); rec.append(dict(v, tile='%d_%d' % (tx, ty), removed_by='Valemont Manor build (island cleared)'))
        for k, v in Bf.items():
            if k not in Cf and k not in seen: seen.add(k); rec.append(dict(v, tile='%d_%d' % (tx, ty), removed_by='manor entrance (road, bridges, bigger island)'))
    json.dump(rec, open(os.path.join(OUT, 'removed_doodads.json'), 'w'), indent=1)

    # ---- readable list ----
    from collections import Counter, defaultdict
    M = ['# Removed round Valemont Manor', '',
         'Everything taken away for the manor and its entrance, so it can be put back or moved. Positions are world X, Y, Z',
         '(the same numbers as `.gps` in game). Files: `removed_spawns.json` and `restore_removed_spawns.sql` (server spawns),',
         '`removed_doodads.json` (client models). To move a spawn, copy its row from the restore SQL and change position_x/y/z.',
         '', '## Server spawns removed by zelda-sql/029 (%d)' % len(items), '', '| What | Guid | X | Y | Z |', '|---|---|---|---|---|']
    for it in sorted(items, key=lambda i: (i['type'], i['name'], i['guid'])):
        M.append('| %s%s | %d | %.1f | %.1f | %.1f |' % (it['name'], ' (object)' if it['type'] == 'gameobject' else '', it['guid'], it['X'], it['Y'], it['Z']))
    M += ['', '## Client models removed from the Elwynn tiles (%d)' % len(rec), '']
    by = defaultdict(list)
    for r in rec: by[r['removed_by']].append(r)
    for why, rs in by.items():
        M += ['### %s (%d)' % (why, len(rs)), '', '| Model | Count |', '|---|---|']
        for nm, n in Counter(r['model'].split('\\')[-1] for r in rs).most_common(): M.append('| %s | %d |' % (nm, n))
        M.append('')
    M += ['Every one of them, with its exact position, rotation and scale, is in `removed_doodads.json`.']
    open(os.path.join(OUT, 'REMOVED.md'), 'w', newline='\n').write('\n'.join(M) + '\n')
    print('spawns %d (%s), client models %d' % (len(items), Counter(i['name'] for i in items).most_common(), len(rec)))

if __name__ == '__main__':
    main(*sys.argv[1:5])
