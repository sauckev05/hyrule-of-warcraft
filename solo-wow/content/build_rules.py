#!/usr/bin/env python3
"""Zelda of Warcraft: the step 1 rules from the ideas checklist. Builds zelda-sql/030_rules.sql.

  - Zul'Gurub opens only after the whole Battlegear of Heroism (T0.5) quest line: the warrior's four
    piece quests, Alliance or Horde version, must all be rewarded (conditions 900020-900034 on area
    trigger 3928, the way in from Stranglethorn).
  - Shield-bound weapons: the world table zelda_shield_bound lists the one-handers that only go in the
    main hand while a shield is in the off hand (ZeldaShieldBound in the core); their tooltip says
    "Requires a shield." in the item's yellow description line.

The core side (ZeldaCommands.cpp): the equip check, the weapon going back to the bags when the shield
comes off, Fury's melee-only weapon effects and the raid lockout.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'zelda-sql', '030_rules.sql')

ZG_TRIGGER = 3928
# (Alliance, Horde) versions of the warrior's T0.5 quests, in the order the line gives them
T05_QUESTS = [
    ('An Earnest Proposition (Bracers of Heroism)', 8912, 8920),
    ('Just Compensation (Belt and Gauntlets of Heroism)', 8937, 8944),
    ("Anthion's Parting Words (Boots, Legplates and Spaulders of Heroism)", 8959, 9022),
    ('Saving the Best for Last (Helm and Breastplate of Heroism)', 9006, 9013),
]
COND0 = 900020                              # 900010-900015 are 010_dungeon_teleports.sql's

SHIELD_BOUND = [
    (18348, "Quel'Serrar"),
    (11902, 'Unfinished Sword of Mastery'),
    (191001, 'Sword of Mastery'),
    (19019, 'Thunderfury, Blessed Blade of the Windseeker'),  # comes back with the raid loot redesign
]
SHIELD_TEXT = 'Requires a shield.'


def q(s):
    return "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"


def build():
    out = ['-- Zelda of Warcraft: step 1 rules (build_rules.py). Applied by the server at startup; safe to apply again.\n']

    # ---------------------------------------------------------------- Zul'Gurub attunement
    rows = []
    cid = COND0
    pieces = []
    for title, alliance, horde in T05_QUESTS:
        a, h, either = cid, cid + 1, cid + 2
        rows.append((a, 8, alliance, 0, 'Zelda: rewarded %d, %s (Alliance)' % (alliance, title)))
        rows.append((h, 8, horde, 0, 'Zelda: rewarded %d, %s (Horde)' % (horde, title)))
        rows.append((either, -2, a, h, 'Zelda: %s, either faction' % title))
        pieces.append(either)
        cid += 3
    both12, both34, final = cid, cid + 1, cid + 2
    rows.append((both12, -1, pieces[0], pieces[1], 'Zelda: T0.5 bracers, belt and gauntlets'))
    rows.append((both34, -1, pieces[2], pieces[3], 'Zelda: T0.5 boots, legplates, spaulders, helm and breastplate'))
    rows.append((final, -1, both12, both34, "Zelda: the whole T0.5 quest line (Zul'Gurub attunement)"))
    out.append("-- Zul'Gurub opens after the whole Battlegear of Heroism quest line\n")
    out.append('DELETE FROM `conditions` WHERE `condition_entry` BETWEEN %d AND %d;\n' % (COND0, final))
    out.append('INSERT INTO `conditions` (`condition_entry`,`type`,`value1`,`value2`,`value3`,`value4`,`flags`,`comments`) VALUES\n')
    out.append(',\n'.join('(%d,%d,%d,%d,0,0,0,%s)' % (e, t, v1, v2, q(c)) for e, t, v1, v2, c in rows) + ';\n')
    out.append('UPDATE `areatrigger_teleport` SET `condition_id` = %d, `status_failed_text` = %s WHERE `id` = %d;\n\n'
               % (final, q("Zul'Gurub stays closed until you have finished the Battlegear of Heroism quest line."), ZG_TRIGGER))

    # ---------------------------------------------------------------- shield-bound weapons
    out.append('-- one-handers that need a shield in the off hand\n')
    out.append('CREATE TABLE IF NOT EXISTS `zelda_shield_bound` (\n'
               '  `entry` mediumint(8) unsigned NOT NULL,\n'
               '  `comment` varchar(100) NOT NULL DEFAULT \'\',\n'
               '  PRIMARY KEY (`entry`)\n'
               ') ENGINE=MyISAM DEFAULT CHARSET=utf8 COMMENT=\'Zelda of Warcraft: weapons that need a shield\';\n')
    out.append('DELETE FROM `zelda_shield_bound`;\n')
    out.append('INSERT INTO `zelda_shield_bound` (`entry`,`comment`) VALUES\n')
    out.append(',\n'.join('(%d,%s)' % (e, q(n)) for e, n in SHIELD_BOUND) + ';\n')
    # the yellow line under the stats; REPLACE keeps it from doubling when the file is applied again
    entries = ', '.join(str(e) for e, _ in SHIELD_BOUND)
    tag = SHIELD_TEXT + ' '
    out.append("UPDATE `item_template` SET `description` = TRIM(CONCAT(%s, REPLACE(REPLACE(`description`, %s, ''), %s, ''))) WHERE `entry` IN (%s);\n"
               % (q(tag), q(tag), q(SHIELD_TEXT), entries))
    with open(OUT, 'w', newline='\n') as f:
        f.write(''.join(out))
    print('wrote', OUT)


if __name__ == '__main__':
    build()
