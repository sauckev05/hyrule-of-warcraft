#!/usr/bin/env python3
"""One armor type (user, 2026-12-23 and 2026-12-25): mail and plate become one, shown as "Armor". An item's armor depends
only on its item level, its slot and its quality, so it grows evenly, with no jump at level 40 (before: a full green set
about 1,360 at 39 and 2,450 at 40). Up to level 10 it stays as it was. Cloth and leather are out of the game already
(007_warrior_gear.sql); cloaks (cloth by subclass) and shields are left alone.

Writes zelda-sql/098_armor_type.sql, run after every file that adds items; the server runs the 09* files again whenever
an earlier file changed something (ZeldaApplyContentSql). Every statement can run again.

    build_armor_type.py [mariadb socket, database]     with them, also reads the pieces that carry extra armor
                                                       (kept in EXTRA below) and prints the before / after

The Armor name itself: solo-wow/tools/armor_type_names.py (ItemSubClass.dbc and SkillLine.dbc in patch-Z).
"""
import collections
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'zelda-sql', '098_armor_type.sql')

# a green chest's armor by item level (its required level is 5 less)
CURVE = [(1, 45), (5, 82), (10, 122), (15, 150), (25, 195), (35, 295), (45, 417), (55, 545), (65, 686), (100, 1001)]
QUALITY = {0: 0.85, 1: 0.93, 2: 1.0, 3: 1.12, 4: 1.19, 5: 1.25}
# by InventoryType: chest and robe, legs, head, shoulders, feet, hands, waist, wrists
SLOT = {5: 1.0, 20: 1.0, 7: 0.875, 1: 0.8125, 3: 0.75, 8: 0.6875, 10: 0.625, 6: 0.5625, 9: 0.4375}
# pieces that always had more armor than others of their level: how much more (measure(), 2026-12-25)
# (and three that would have lost more than a tenth: kept where they were)
EXTRA = {
    7922: 1.20, 9625: 1.25, 190836: 1.28,
    1717: 1.10, 3844: 1.10, 4815: 1.10, 6459: 1.10, 6460: 1.10, 6731: 1.14, 6742: 1.21, 6907: 1.35, 7688: 1.10, 7919:
    1.43, 7921: 1.40, 7930: 1.20, 7933: 1.22, 7934: 1.27, 7963: 1.10, 8198: 1.23, 9409: 1.10, 11604: 1.32, 11605:
    1.24, 11606: 1.10, 11703: 1.49, 11927: 1.42, 12557: 1.19, 12610: 1.23, 12611: 1.26, 12612: 1.32, 12613: 1.25,
    12614: 1.29, 12633: 1.23, 12641: 1.10, 13502: 1.40, 13955: 1.44, 15141: 1.10, 15413: 1.23, 16574: 1.10, 17013:
    1.30, 17014: 1.32, 17734: 1.51, 18351: 1.51, 18383: 1.35, 18503: 1.20, 18521: 1.22, 18690: 1.23, 18712: 1.61,
    18718: 1.09, 18861: 1.23, 19148: 1.25, 19509: 1.10, 19693: 1.09, 19694: 1.22, 19822: 1.12, 20039: 1.13, 20056:
    1.10, 20184: 1.14, 20476: 1.10, 20477: 1.10, 20478: 1.10, 20710: 1.13, 21503: 1.19, 21706: 1.14, 22410: 1.10,
    190703: 1.10, 190713: 1.10, 190715: 1.10, 190731: 1.08, 190832: 1.37}


def base(level):
    level = max(CURVE[0][0], min(level, CURVE[-1][0]))
    for (a, x), (b, y) in zip(CURVE, CURVE[1:]):
        if level <= b:
            return x + (y - x) * (level - a) / (b - a)


def armor(level, slot, quality, extra=1.0):
    return int(base(level) * SLOT[slot] * QUALITY.get(quality, 1.0) * extra + 0.5)


def base_sql():
    parts = ['WHEN `ItemLevel` <= %d THEN %d' % CURVE[0]]
    for (a, x), (b, y) in zip(CURVE, CURVE[1:]):
        parts.append('WHEN `ItemLevel` <= %d THEN %d + %d * (`ItemLevel` - %d) / %d' % (b, x, y - x, a, b - a))
    return 'CASE %s ELSE %d END' % (' '.join(parts), CURVE[-1][1])


def write_sql():
    slot = 'CASE `InventoryType` %s END' % ' '.join('WHEN %d THEN %s' % kv for kv in sorted(SLOT.items()))
    quality = 'CASE `Quality` %s ELSE 1 END' % ' '.join('WHEN %d THEN %s' % kv for kv in sorted(QUALITY.items()))
    slots = ', '.join(map(str, sorted(SLOT)))
    where = '`class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (%s)' % slots
    out = ['-- Zelda of Warcraft: one armor type (build_armor_type.py). Mail and plate are one, subclass 3, which the client\n'
           '-- names Armor; the armor comes from the item level, the slot and the quality alone. After every file that adds\n'
           '-- items; the server runs it again when one of them changed.\n'
           '-- the values before it, kept once (to go back: UPDATE item_template i JOIN zelda_armor_before b USING (entry)\n'
           '-- SET i.armor = b.armor, i.subclass = b.subclass, and take this file away)\n'
           'CREATE TABLE IF NOT EXISTS `zelda_armor_before` (PRIMARY KEY (`entry`)) AS\n'
           '    SELECT `entry`, `armor`, `subclass` FROM `item_template` WHERE `class` = 4 AND `subclass` IN (3, 4);\n\n'
           'UPDATE `item_template` SET `armor` = ROUND((%s) * (%s) * (%s))\n WHERE %s;\n' % (base_sql(), slot, quality, where)]
    if EXTRA:
        out.append('\n-- pieces that carry extra armor keep their share of it\n')
        by = collections.defaultdict(list)
        for entry, share in EXTRA.items():
            by[share].append(entry)
        for share, entries in sorted(by.items()):
            out.append('UPDATE `item_template` SET `armor` = ROUND(`armor` * %.2f) WHERE `entry` IN (%s) AND %s;\n'
                       % (share, ', '.join(map(str, sorted(entries))), where))
    out.append('\nUPDATE `item_template` SET `subclass` = 3 WHERE `class` = 4 AND `subclass` = 4;\n'
               '\n-- no Plate Mail to learn at level 40 any more\n'
               'DELETE FROM `npc_trainer` WHERE `spell` = 7109;\n'
               'DELETE FROM `npc_trainer_template` WHERE `spell` = 7109;\n'
               '-- a new warrior no longer starts with Leather (cloaks still need Cloth, which the client names Cloaks)\n'
               'DELETE FROM `playercreateinfo_spell` WHERE `class` = 1 AND `Spell` = 9077;\n'
               'UPDATE `playercreateinfo_skills` SET `classMask` = `classMask` & ~1 WHERE `skill` = 414 AND `classMask` & 1;\n')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(out))
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')


def query(sock, db, sql):
    r = subprocess.run(['mariadb', '-S', sock, db, '-N', '-B', '-e', sql], capture_output=True, text=True, check=True)
    return [line.split('\t') for line in r.stdout.splitlines()]


def measure(sock, db):
    """from a database without 098: the extra-armor pieces, and what changes"""
    rows = [(int(a), n, *map(int, r)) for a, n, *r in query(sock, db,
            'select i.entry, i.name, InventoryType, subclass, Quality, ItemLevel, RequiredLevel, armor, r.entry is null '
            'from item_template i left join zelda_removed_item r on r.entry = i.entry where class = 4 and subclass in (3, 4) '
            'and armor > 0 and InventoryType in (%s)' % ', '.join(map(str, SLOT)))]
    norm = collections.defaultdict(list)
    for r in rows:
        norm[r[3], r[4], r[5]].append(r[7] / SLOT[r[2]])
    norm = {k: statistics.median(v) for k, v in norm.items() if len(v) >= 3}

    def usual(sub, quality, level):
        near = sorted((abs(l - level), v) for (s, q, l), v in norm.items() if (s, q) == (sub, quality))
        return near[0][1] if near and near[0][0] <= 2 else None
    extra = {}
    for r in rows:
        u = usual(r[3], r[4], r[5])
        if not u or r[5] < 5 or r[7] / SLOT[r[2]] / u <= 1.08:
            continue
        plain = armor(r[5], r[2], r[4])
        # plate's scale hardly changes: its extra stays as it was; mail's grows a lot, so there a piece is a tenth over the
        # new scale, or what it had if that is more
        new = plain * r[7] / SLOT[r[2]] / u if r[3] == 4 else max(plain * 1.1, r[7])
        extra[r[0]] = round(new / plain, 2)
    return rows, extra


if __name__ == '__main__':
    if len(sys.argv) > 2:
        rows, extra = measure(*sys.argv[1:3])
        names = {r[0]: r for r in rows}
        for e, x in sorted(extra.items(), key=lambda kv: -kv[1]):
            r = names[e]
            print(e, r[1], 'slot', r[2], 'sub', r[3], 'q', r[4], 'ilvl', r[5], 'armor', r[7], 'x%.2f' % x, '' if r[8] else '(removed)')
    write_sql()
