#!/usr/bin/env python3
"""No lockpicking in a warrior's game (user, 2026-12-26: "remove the key chest items since we are not using a rogue to open
those and remove all the chest that also need a key").

  * the locked boxes (lockboxes, locked chests, junkboxes) and the skeleton keys: gone from every loot table, vendor and trainer
  * the world's chests with a lockpicking lock: their spawns are deleted, and written down in tools/removed/locked_chests.sql
Doors, cages and altars that take a key found in the same place stay, and so do quest things that take an item.
Writes zelda-sql/097_no_locks.sql (a 09* file: applied again after any other change, as 007 refills zelda_removed_item).

  build_no_locks.py <mariadb socket> <database> <dbc.MPQ>
"""
import os, struct, subprocess, sys
SOCK, DB, MPQ = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../tools')
from mpq import Archive
def rows(q): return [l.split('\t') for l in subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '--batch', '-e', q], capture_output=True, text=True, check=True).stdout.splitlines()]
d = Archive(MPQ).read('DBFilesClient\\Lock.dbc'); n, f, r, s = struct.unpack('<4I', d[4:20])
PICK = {v[0] for v in (struct.unpack_from('<%dI' % f, d, 20 + i * r) for i in range(n)) if any(v[1 + j] == 2 and v[9 + j] == 1 for j in range(8))}
QUEST_BOXES = {7209, 7868, 7869, 5046, 3746}        # Tazan's Satchel has its own key; the others belong to quests or to nobody
boxes = [(int(e), nm) for e, nm, l in rows('select entry,name,lockid from item_template where lockid>0') if int(l) in PICK and int(e) not in QUEST_BOXES]
keys = [(int(e), nm) for e, nm in rows("select entry,name from item_template where name like '%Skeleton Key' and entry between 15869 and 15872")]
# a quest a warrior can take asks for what is inside: that chest would have to stay
asked = {int(x[0]) for i in range(1, 5) for x in rows(f'select ReqItemId{i} from quest_template where ReqItemId{i}>0 and (RequiredClasses=0 or RequiredClasses&1)')}
chests, stay = [], []
for e, nm, lk, loot, ct in rows('select t.entry,t.name,t.data0,t.data1,count(g.guid) from gameobject_template t join gameobject g on g.id=t.entry where t.type=3 group by t.entry'):
    if int(lk) not in PICK: continue
    need = [i for i, in rows(f'select item from gameobject_loot_template where entry={loot} and ChanceOrQuestChance<0') if int(i) in asked]
    (stay if need else chests).append((int(e), nm, int(ct), need))
if '-v' in sys.argv:
    print('boxes', boxes); print('keys', keys); print('chests', [(c[1], c[2]) for c in chests], sum(c[2] for c in chests)); print('STAY', stay)
I = ', '.join(str(e) for e, _ in boxes + keys); C = ', '.join(str(c[0]) for c in chests)
out = ['-- No lockpicking (build_no_locks.py): locked boxes, skeleton keys and the chests that only a rogue opens are gone.\n',
       'INSERT IGNORE INTO `zelda_removed_item` (`entry`) VALUES %s;\n' % ', '.join(f'({e})' for e, _ in boxes + keys)]
for t in ('creature', 'gameobject', 'reference', 'pickpocketing', 'item', 'fishing'):
    out.append(f'DELETE FROM `{t}_loot_template` WHERE `item` IN ({I}) AND `mincountOrRef` > 0;\n')
for t in ('npc_vendor', 'npc_vendor_template'): out.append(f'DELETE FROM `{t}` WHERE `item` IN ({I});\n')
teach = [x[0] for x in rows(f'select Id from spell_template where Effect1=24 and EffectItemType1 in ({", ".join(str(e) for e, _ in keys)})')]
teach += [x[0] for x in rows(f'select Id from spell_template where Effect1=36 and EffectTriggerSpell1 in ({", ".join(teach)})')]
for t in ('npc_trainer', 'npc_trainer_template'): out.append(f'DELETE FROM `{t}` WHERE `spell` IN ({", ".join(teach)});\n')
g = f'(SELECT `guid` FROM `gameobject` WHERE `id` IN ({C}))'
tables = {x[0] for x in rows('show tables')}
for t in ('pool_gameobject', 'game_event_gameobject'):
    if t in tables: out.append(f'DELETE FROM `{t}` WHERE `guid` IN {g};\n')
if 'pool_gameobject_template' in tables: out.append(f'DELETE FROM `pool_gameobject_template` WHERE `id` IN ({C});\n')
if 'gameobject_spawn_entry' in tables: out.append(f'DELETE FROM `gameobject_spawn_entry` WHERE `guid` IN {g};\n')
out.append(f'DELETE FROM `gameobject` WHERE `id` IN ({C});\n')
open(HERE + '/zelda-sql/097_no_locks.sql', 'w', newline='\n').writelines(out)
# the record, to put them back
cols = [x[0] for x in rows('show columns from gameobject')]
rec = ['-- Removed 2026-12-26 (user: "remove all the chest that also need a key"): the world chests with a lockpicking lock.\n',
       '-- To bring them back, run this and take their entries out of build_no_locks.py.\n']
for x in rows(f'select g.*,t.name from gameobject g join gameobject_template t on t.entry=g.id where g.id in ({C}) order by g.id,g.guid'):
    rec.append('INSERT INTO `gameobject` (%s) VALUES (%s); -- %s\n' % (', '.join(f'`{c}`' for c in cols), ', '.join("'%s'" % v for v in x[:-1]), x[-1]))
if 'pool_gameobject' in tables:
    pc = [x[0] for x in rows('show columns from pool_gameobject')]
    for x in rows(f'select * from pool_gameobject where guid in {g}'): rec.append('INSERT INTO `pool_gameobject` (%s) VALUES (%s);\n' % (', '.join(f'`{c}`' for c in pc), ', '.join("'%s'" % v.replace("'", "''") for v in x)))
open(HERE + '/../tools/removed/locked_chests.sql', 'w', newline='\n').writelines(rec)
print(len(boxes), 'boxes', len(keys), 'keys', len(chests), 'kinds of chest', sum(c[2] for c in chests), 'spawns; record', len(rec), 'lines')
