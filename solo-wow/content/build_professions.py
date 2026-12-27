#!/usr/bin/env python3
"""Professions (user, 2026-12-26): made and learned only with a trainer, in his own window; recipes still drop, each from ONE
enemy ("one home"), at 100 / 50 / 25 / 10 % by the recipe's colour, never again once learned; learned at any skill.

Writes zelda-sql/096_professions.sql (a 09* file, after what the others change):
  zelda_recipe        every recipe: spell, profession, category, the skill it takes to MAKE it, how it is learned (0 with the
                      profession, 1 from the trainer, 2 an enemy, 3 a vendor, 4 a quest, 5 a chest), where, and the map pin
  the shared drops    out of every loot table (the server drops them, ZeldaRecipeLoot)
  recipe items        readable at any skill, without a specialty

  build_professions.py <mariadb socket> <database> <Data folder> [-v]
"""
import collections, os, re, struct, subprocess, sys
SOCK, DB, DATA = sys.argv[1:4]; V = '-v' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../tools')
from mpq import Archive
ARCH = [Archive(os.path.join(DATA, n)) for n in ('patch-Z.MPQ', 'patch-2.MPQ', 'dbc.MPQ')]
def dbc(name):
    for a in ARCH:
        try: d = a.read('DBFilesClient\\' + name + '.dbc')
        except Exception: d = None
        if d:
            n, f, r, s = struct.unpack('<4I', d[4:20]); st = 20 + n * r
            return [struct.unpack_from('<%dI' % f, d, 20 + i * r) for i in range(n)], lambda o: d[st + o:d.index(b'\0', st + o)].decode('latin1')
fl = lambda u: struct.unpack('<f', struct.pack('<I', u))[0]
def rows(q): return [l.split('\t') for l in subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '--batch', '-e', q], capture_output=True, text=True, check=True).stdout.splitlines()]

# the professions of the window; Leatherworking is part of Outfitting (197, Tailoring's skill line)
SKILL = {164: 164, 165: 197, 171: 171, 197: 197, 202: 202, 333: 333, 185: 185, 129: 129, 186: 186}
sp = {int(x[0]): x[1:] for x in rows('select Id,SpellName,Effect1,EffectItemType1,Reagent1,EffectTriggerSpell1,EffectMiscValue1,EquippedItemClass,EquippedItemInventoryTypeMask,EquippedItemSubClassMask from spell_template')}
it = {int(x[0]): dict(name=x[1], q=int(x[2]), cls=int(x[3]), sub=int(x[4]), inv=int(x[5]), lvl=int(x[6]), s=(int(x[7]), int(x[8])), rank=int(x[9]), skill=int(x[10])) for x in
      rows('select entry,name,Quality,class,subclass,InventoryType,RequiredLevel,spellid_1,spellid_2,RequiredSkillRank,RequiredSkill from item_template')}
removed = {int(x[0]) for x in rows('select entry from zelda_removed_item')}
def taught(s): return int(sp[s][4]) if s in sp and sp[s][1] == '36' else s
trainer = {}
for t in ('npc_trainer', 'npc_trainer_template'):
    for s, c, k in rows(f'select spell,max(spellcost),max(reqskillvalue) from {t} group by spell'):
        trainer[taught(int(s))] = (int(c), int(k))
papers = collections.defaultdict(list)
for e, x in it.items():
    if x['cls'] == 9 and e not in removed:
        for s in x['s']:
            if s and s != 483: papers[taught(s)].append(e)

# ---- where things are
NAMES = {389: 'Ragefire Chasm', 36: 'The Deadmines', 43: 'Wailing Caverns', 33: 'Shadowfang Keep', 48: 'Blackfathom Deeps', 34: 'The Stockade', 90: 'Gnomeregan',
         47: 'Razorfen Kraul', 189: 'Scarlet Monastery', 129: 'Razorfen Downs', 70: 'Uldaman', 209: "Zul'Farrak", 349: 'Maraudon', 109: 'Sunken Temple',
         230: 'Blackrock Depths', 229: 'Blackrock Spire', 289: 'Scholomance', 329: 'Stratholme', 429: 'Dire Maul', 249: "Onyxia's Lair", 409: 'Molten Core',
         469: 'Blackwing Lair', 309: "Zul'Gurub", 509: "Ruins of Ahn'Qiraj", 531: "Temple of Ahn'Qiraj", 533: 'Naxxramas'}
RAIDS = {249, 409, 469, 309, 509, 531, 533}
wma, ws = dbc('WorldMapArea'); at, ats = dbc('AreaTable'); area = {a[0]: next((ats(o) for o in a[11:13] if o), '') for a in at}
MAPS = [(v[1], v[2], area.get(v[2]) or ws(v[3]), fl(v[4]), fl(v[5]), fl(v[6]), fl(v[7])) for v in wma if v[2] and v[1] in (0, 1) and fl(v[4]) != fl(v[5])]
zone_of = {}
zcol = [x[0] for x in rows('show columns from creature_zone')]
for x in rows('select * from creature_zone'): zone_of[int(x[0])] = int(x[1])
def pin(mp, x, y, zone=0):
    c = [m for m in MAPS if m[0] == mp and m[4] < y < m[3] and m[6] < x < m[5]]
    c.sort(key=lambda m: (m[1] != zone, (m[3] - m[4]) * (m[5] - m[6])))
    if not c: return ('', 0, 0.0, 0.0)
    m = c[0]; return (m[2], 2 - m[0], (m[3] - y) / (m[3] - m[4]), (m[5] - x) / (m[5] - m[6]))   # zone name, continent (1 Kalimdor, 2 Eastern Kingdoms), x, y
trig = {v[0]: (v[1], fl(v[2]), fl(v[3])) for v in dbc('AreaTrigger')[0]}
door = {}
for i, m in rows('select id,target_map from areatrigger_teleport'):
    if int(m) in NAMES and int(i) in trig and trig[int(i)][0] in (0, 1): door.setdefault(int(m), trig[int(i)])
# raids and wings whose way in lies inside another dungeon: that dungeon's door
for a, b in ((409, 230), (469, 229), (533, 329)): door.setdefault(a, door.get(b))
# the zone each door is shown in, where two zones' maps overlap
DOOR_ZONE = {389: 1637, 36: 40, 43: 17, 33: 130, 48: 331, 34: 1519, 90: 1, 47: 17, 189: 85, 129: 17, 70: 3, 209: 440, 349: 405, 109: 8, 230: 46, 229: 46, 289: 28,
             329: 139, 429: 357, 249: 15, 409: 46, 469: 46, 309: 33, 509: 1377, 531: 1377, 533: 139}
def place(mp, x, y, zone=0):
    """(place's name, zone on the map, continent, x, y)"""
    if mp in NAMES:
        d = door.get(mp); p = pin(*d, DOOR_ZONE[mp]) if d else ('', 0, 0.0, 0.0); return (NAMES[mp],) + p
    p = pin(mp, x, y, zone); return (p[0] or 'the wilds',) + p
spawn = {}
for g, e, m, x, y in rows('select guid,id,map,position_x,position_y from creature order by guid'):
    if int(m) in NAMES or int(m) in (0, 1): spawn.setdefault(int(e), (int(m), float(x), float(y), zone_of.get(int(g), 0)))
cr = {int(x[0]): (x[1], int(x[2]), int(x[3]), int(x[4])) for x in rows('select entry,name,MaxLevel,`Rank`,LootId from creature_template')}

# ---- who drops what now
ref = collections.defaultdict(list)
for e, i, c, m in rows('select entry,item,ChanceOrQuestChance,mincountOrRef from reference_loot_template'):
    if int(m) > 0: ref[int(e)].append(int(i))
loot = collections.defaultdict(set)
for e, i, c, m in rows('select entry,item,abs(ChanceOrQuestChance),mincountOrRef from creature_loot_template'):
    for k in ([int(i)] if int(m) > 0 else ref.get(-int(m), [])): loot[k].add(int(e))
by_loot = collections.defaultdict(list)
for e, x in cr.items():
    if x[3] and e in spawn: by_loot[x[3]].append(e)
chest = {}
for i, e, n, m, x, y in rows('select l.item,t.entry,t.name,g.map,g.position_x,g.position_y from gameobject_loot_template l join gameobject_template t on t.data1=l.entry and t.type=3 join gameobject g on g.id=t.entry where l.mincountOrRef>0 and l.ChanceOrQuestChance>=50'):
    if int(i) in it and it[int(i)]['cls'] == 9: chest.setdefault(int(i), (int(e), n, int(m), float(x), float(y)))
vendor = {}
for i, e in rows('select v.item,min(v.entry) from npc_vendor v join creature c on c.id=v.entry group by v.item'): vendor[int(i)] = int(e)
quest = {}
for k in range(1, 7):
    for pre in ('RewItemId', 'RewChoiceItemId'):
        if pre == 'RewItemId' and k > 4: continue
        for i, q, t, n in rows(f'select q.{pre}{k},q.entry,q.Title,min(r.id) from quest_template q left join creature_questrelation r on r.quest=q.entry where q.{pre}{k}>0 and (q.RequiredClasses=0 or q.RequiredClasses&1) group by q.entry'):
            quest.setdefault(int(i), (t, int(n) if n not in ('NULL', '') else 0))
bosses = []
for mp, e in {(int(m), int(e)) for m, e in rows('select d.MapId,i.creditEntry from instance_encounters i join instance_dungeon_encounters d on d.Id=i.entry where i.creditType=0')}:
    if e in spawn and spawn[e][0] == mp and cr[e][3] and mp in NAMES: bosses.append((e, mp, cr[e][1]))
bosses.sort()

# ---- categories (the addon has their names)
SLOT = {1: 5, 3: 6, 5: 7, 20: 7, 9: 8, 10: 9, 6: 10, 7: 11, 8: 12, 16: 13, 2: 14, 11: 15, 12: 16, 14: 4, 4: 54, 23: 4}
def cat(skill, s, x):
    if skill == 333 and x is None:
        c, inv, sub = int(sp[s][6]), int(sp[s][7]), int(sp[s][8]); n = sp[s][0]
        for w, k in (('2H Weapon', 61), ('Weapon', 60), ('Shield', 62), ('Chest', 63), ('Bracer', 64), ('Gloves', 65), ('Cloak', 66), ('Boots', 67)):
            if w in n: return k
        return 60
    n, c, sub, inv = x['name'], x['cls'], x['sub'], x['inv']
    if skill == 185: return 72 if re.search(r'Juice|Tea|Milk|Drink|Rum|Water|Brew', n) else 70
    if skill == 129: return 81 if 'Venom' in n else 80
    if skill == 186: return 90
    if c == 2: return 2 if inv == 17 else 3 if sub in (2, 3, 16, 18) else 1
    if c == 4 and inv in SLOT: return SLOT[inv]
    if c == 1: return 53
    if c == 11: return 56
    if c == 6: return 51
    if skill == 171: return 46 if 'Flask' in n else 45 if 'Elixir' in n else 47 if re.search(r'Oil$|Bar$|Essence|Dye', n) else 44
    if skill == 333: return 68 if re.search(r'Wand|Oil', n) else 42 if 'Rod' in n else 43
    if skill == 164: return 40 if re.search(r'(Sharpening|Weight|Grinding) ?[Ss]tone|Weightstone', n) else 42 if re.search('Rod|Key', n) else 41 if re.search('Spike|Buckle|Counterweight|Spurs|Chain', n) else 43
    if skill in (165, 197): return 55 if re.search('Armor Kit|Threads|Spellthread', n) else 43
    if skill == 202: return 50 if 'Scope' in n else 52 if re.search('Rocket|Firework', n) else 48 if re.search('Bomb|Dynamite|Grenade|Charge|Sapper|Mortar|Explosive|Detonator|Big One', n) else 43 if c == 7 and sub in (0, 1) else 49
    return 43

abil, _ = dbc('SkillLineAbility'); recipes, seen = [], set()
for v in abil:
    if v[1] not in SKILL or v[2] in seen or v[2] not in sp: continue
    s = v[2]; name, eff, prod, rea = sp[s][0], int(sp[s][1]), int(sp[s][2]), sp[s][3]
    if rea == '0' or eff not in (24, 53, 54): continue
    if eff == 24 and (prod in removed or prod not in it): continue
    if 'NYI' in name or (eff == 24 and re.search('NYI|Deprecated|^Test', it[prod]['name'])) or name.startswith('QA'): continue
    seen.add(s); x = it[prod] if eff == 24 else None; ps = papers.get(s, [])
    lvl = x['lvl'] if x else 0
    r = dict(s=s, name=x['name'] if x else re.sub(' +', ' ', name), line=v[1], skill=SKILL[v[1]], cat=cat(v[1], s, x), prod=prod if x else 0, lvl=lvl, papers=ps, q=max([it[p]['q'] for p in ps] or [1]))
    if s in trainer: r.update(how=1, cost=trainer[s][0], need=trainer[s][1])
    elif ps:
        r['need'] = max(it[p]['rank'] for p in ps); r['cost'] = 0
        v_, q_, c_ = next((p for p in ps if p in vendor), 0), next((p for p in ps if p in quest), 0), next((p for p in ps if p in chest), 0)
        r['how'] = 3 if v_ else 4 if q_ else 5 if c_ else 2; r['paper'] = v_ or q_ or c_ or ps[0]
    else: r.update(how=0 if v[10] <= 100 else 1, need=1 if v[10] <= 100 else max(1, v[11] - 25), cost=0 if v[10] <= 100 else max(100, v[11] * 60))
    recipes.append(r)

# ---- one home each: an enemy only it has stays; the shared ones and the ones nobody has go to a dungeon boss of their level
load = collections.Counter(); report = []
want = lambda r: r['lvl'] if r['lvl'] > 5 else max(5, round(r['need'] / 5))
for r in recipes:
    if r['how'] != 2: continue
    p = r['paper']; who = sorted({e for l in loot[p] for e in by_loot[l]})
    real = [e for e in who if cr[e][2] in (1, 2, 3, 4)]
    r['who'] = who
    if len({cr[e][0] for e in who}) == 1 and cr[who[0]][2] >= 1: r['home'] = who[0]; load[who[0]] += 1; r['kept'] = True
for r in sorted((r for r in recipes if r['how'] == 2 and 'home' not in r), key=lambda r: (want(r), r['s'])):
    raid = r['q'] >= 4; L = want(r)
    pool = [b for b in bosses if (b[1] in RAIDS) == raid]
    fit = [b for b in pool if raid or L - 3 <= b[2] <= L + 6] or sorted(pool, key=lambda b: abs(b[2] - L))[:6]
    b = min(fit, key=lambda b: (load[b[0]], abs(b[2] - L - 2), b[0])); r['home'] = b[0]; load[b[0]] += 1
RATE = {0: 100, 1: 100, 2: 50, 3: 25, 4: 10, 5: 10}
esc = lambda t: t.replace("'", "''")
val = []
for r in sorted(recipes, key=lambda r: (r['skill'], r['cat'], r['need'], r['s'])):
    who, pl, home, ch = '', ('', '', 0, 0.0, 0.0), 0, 0
    if r['how'] == 2:
        home = r['home']; who = cr[home][0]; pl = place(*spawn[home]); ch = RATE[r['q']]
    elif r['how'] == 3:
        e = vendor[r['paper']]; who = cr[e][0]; pl = place(*spawn[e]) if e in spawn else pl
    elif r['how'] == 4:
        t, n = quest[r['paper']]; who = 'Quest: ' + t; pl = place(*spawn[n]) if n in spawn else pl
    elif r['how'] == 5: c = chest[r['paper']]; who = c[1]; pl = place(c[2], c[3], c[4])
    r['place'] = pl; r['whoname'] = who
    val.append("(%d, %d, %d, %d, %d, %d, %d, %d, %d, '%s', '%s', '%s', %d, %.4f, %.4f)" % (r['s'], r['skill'], r['cat'], max(1, r['need']), r['how'], r['cost'], r.get('paper', 0), home, ch, esc(who), esc(pl[0]), esc(pl[1]), pl[2], pl[3], pl[4]))
drop = sorted({p for r in recipes if r['how'] == 2 for p in r['papers']})
allp = sorted({p for r in recipes for p in r['papers']})
def chunks(l, n=200): return [l[i:i + n] for i in range(0, len(l), n)]
out = ['-- Professions (build_professions.py): every recipe, its skill, how it is learned and where it is.\n', 'DROP TABLE IF EXISTS `zelda_recipe`;\n',
       'CREATE TABLE `zelda_recipe` (`spell` INT UNSIGNED NOT NULL PRIMARY KEY, `skill` SMALLINT UNSIGNED NOT NULL, `cat` TINYINT UNSIGNED NOT NULL, `need` SMALLINT UNSIGNED NOT NULL, `how` TINYINT UNSIGNED NOT NULL, `cost` INT UNSIGNED NOT NULL, `paper` INT UNSIGNED NOT NULL, `home` INT UNSIGNED NOT NULL, `chance` TINYINT UNSIGNED NOT NULL, `who` VARCHAR(100) NOT NULL, `place` VARCHAR(60) NOT NULL, `zone` VARCHAR(60) NOT NULL, `continent` TINYINT UNSIGNED NOT NULL, `x` FLOAT NOT NULL, `y` FLOAT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8;\n']
for c in chunks(val, 100): out.append('INSERT INTO `zelda_recipe` VALUES\n' + ',\n'.join(c) + ';\n')
for c in chunks(drop):
    for t in ('creature', 'gameobject', 'reference', 'item', 'pickpocketing', 'fishing'):
        out.append('DELETE FROM `%s_loot_template` WHERE `item` IN (%s) AND `mincountOrRef` > 0;\n' % (t, ', '.join(map(str, c))))
for c in chunks(allp): out.append('UPDATE `item_template` SET `RequiredSkill` = 0, `RequiredSkillRank` = 0, `requiredspell` = 0 WHERE `entry` IN (%s);\n' % ', '.join(map(str, c)))
# what a specialist made only a specialist could use: anyone now
out.append('UPDATE `item_template` SET `requiredspell` = 0 WHERE `requiredspell` IN (9787, 9788, 17039, 17040, 17041, 10656, 10658, 10660, 20219, 20222);\n')
open(HERE + '/zelda-sql/096_professions.sql', 'w', newline='\n').writelines(out)
c = collections.Counter(r['how'] for r in recipes)
print(len(recipes), 'recipes', dict(c), 'kept homes', sum('kept' in r for r in recipes), 'bosses used', len({r['home'] for r in recipes if 'home' in r}), 'of', len(bosses), 'most on one', max(load.values()))
if V:
    for s in sorted(set(SKILL.values())): print(s, dict(sorted(collections.Counter(r['cat'] for r in recipes if r['skill'] == s).items())))
    print('no place', [(r['name'], r['how'], r['whoname']) for r in recipes if r['how'] >= 2 and not r['place'][1]][:40])
    print('how0', [r['name'] for r in recipes if r['how'] == 0]); print('odd trainer', [(r['name'], r['need']) for r in recipes if r['how'] == 1 and r['s'] not in trainer])
    for r in sorted((r for r in recipes if r['how'] == 2), key=want)[::9]: print(want(r), r['name'], 'q', r['q'], '->', r['whoname'], cr[r['home']][1], r['place'])
