#!/usr/bin/env python3
"""The auction house's stock (user, 2026-12-26): everything but uncommon gear and crafted things, one of each.

Reads a copy of the PC's world database (all other content applied) and writes zelda-sql/033_auction_house.sql:
table zelda_auction_item (entry, cat, price, pack, use). price = the old auction price of ONE piece in copper (vendor
buy price, x4 rare, x8 epic, x2 uncommon as ahbot.conf had it); the server multiplies it by Zelda.AuctionPriceRate (10).
use: 1 crafting, 2 quests. The categories are the addon's (ZeldaHUD/auction.lua); keep the numbers in step.

  build_auction.py <mariadb socket> <database>
"""
import os, re, subprocess, sys
SOCK, DB = sys.argv[1:3]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zelda-sql', '033_auction_house.sql')

def rows(sql):
    r = subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '--batch', '-e', sql], capture_output=True, text=True, check=True).stdout
    return [l.split('\t') for l in r.splitlines()]
def ids(sql): return {int(r[0]) for r in rows(sql)}

crafted = ids('select distinct EffectItemType%d from spell_template where 0' % 1)
for i in (1, 2, 3):
    crafted |= ids(f'select distinct EffectItemType{i} from spell_template where Effect{i}=24 and Reagent1>0')
reagent = set()
for i in range(1, 9): reagent |= ids(f'select distinct Reagent{i} from spell_template where Reagent{i}>0')
quest = set()
for i in range(1, 5): quest |= ids(f'select distinct ReqItemId{i} from quest_template where ReqItemId{i}>0')
found = set()
for t in ('creature', 'gameobject', 'reference', 'fishing', 'skinning', 'item', 'disenchant', 'pickpocketing'):
    found |= ids(f'select distinct item from {t}_loot_template')
always = ids('select item from npc_vendor where maxcount=0') | ids('select item from npc_vendor_template where maxcount=0')
found |= ids('select item from npc_vendor') | ids('select item from npc_vendor_template')
removed = ids('select entry from zelda_removed_item')

# ---- categories (the addon has the same numbers)
ONE, TWO, RANGED, SHIELD = 1, 2, 3, 4
HEAD, SHOULDER, CHEST, WRIST, HAND, WAIST, LEGS, FEET, CLOAK, NECK, RING, TRINKET = range(5, 17)
CLOTH, ORE, GEM, HERB, HIDE, MEAT, PARTS, ELEMENT, ENCHANT, QUEST, FOOD, RECIPE, BAG, PET = range(21, 35)
SLOT = {1: HEAD, 3: SHOULDER, 5: CHEST, 20: CHEST, 9: WRIST, 10: HAND, 6: WAIST, 7: LEGS, 8: FEET, 16: CLOAK, 2: NECK,
        11: RING, 12: TRINKET, 14: SHIELD, 23: TRINKET}
PETS = {8489, 8490, 8491, 8492, 8494, 8498, 8499, 10822, 11027, 20769}
FOODS = {1401, 1703, 2091, 2633, 4656, 4479, 4480, 4481, 5066, 5206, 7097, 7806, 7807, 7808, 9260, 9451, 11415, 12820,
         17747, 18300, 20709, 21114, 21151}
FIXED = {2589: CLOTH, 2592: CLOTH, 4306: CLOTH, 4338: CLOTH, 14047: CLOTH, 14256: CLOTH}
# what a recipe can also make, but skinning, enemies and disenchanting give (user, 2026-12-26: "add them"): leather, the
# greater enchanting essences, the elemental essences and Elemental Fire (the other three elementals were in already)
ALSO = {2318: HIDE, 2319: HIDE, 4234: HIDE, 4304: HIDE, 8170: HIDE,
        10939: ENCHANT, 11082: ENCHANT, 11135: ENCHANT, 11175: ENCHANT, 16203: ENCHANT,
        7082: ELEMENT, 7076: ELEMENT, 7078: ELEMENT, 12808: ELEMENT, 7080: ELEMENT, 12803: ELEMENT, 7068: ELEMENT}
WORDS = [  # the first that matches the name
    (ENCHANT, r'(Dust|Essence|Nexus Crystal|(Glimmering|Glowing|Radiant|Brilliant) Shard)$'),
    (CLOTH, r'Silk$'),
    (GEM, r'(Pearl|Emerald|Sapphire|Opal|Ruby|Diamond|Citrine|Jade|Moonstone|Malachite|Agate|Shadowgem|Tigerseye|Aquamarine|Arcane Crystal|Obsidian Shard|Power Crystal|Souldarite|Guardian Stone|Blood of the Mountain)$'),
    (ORE, r'(\bOre|(Rough|Coarse|Heavy|Solid|Dense) Stone|Vitriol|Salt|Residue|Dark Iron Scraps)$'),
    (HIDE, r'(Hide|hide|Leather|Leather Scraps|[Ss]cales?|Carapace|Hair|Feather|Sinew|Dreamscale|Armorfish Scale)$'),
    (MEAT, r'(Meat|Flesh|Flank|Ribs?|Egg|Snout|Liver|Wing|Tail|Claw Meat|Spider Leg|Crawler Claw|Tenderloin|Snapper|Catfish|Squid|Bass|Grouper|Lobster|Mightfish|Sagefish|Smallfish|Frenzy|Trout|Redgill|Mackerel|Halibut|Yellowtail|Albacore|Cod|Salmon|Eel|Armorfish|Blackmouth|Deviate Fish|Tuber|Shellfish|Mudskunk|Murloc Fin|Intestines|Fish Oil|Okra|Dig Rat)$'),
    (ELEMENT, r'^(Breath of Wind|Core of Earth|Elemental|Globe of Water|Heart of|Ichor of|Living|Righteous Orb|Dark Rune|Core of Elements|Morrowgrain)'),
]
# things without any price: one piece, by what they are
NOPRICE = {5833: 100, 7191: 800, 12219: 20000, 18704: 1000000, 18401: 1000000, 12731: 1000000, 18335: 20000, 11754: 2000,
           20513: 4000, 20514: 20000, 20515: 60000, 21024: 4000, 12820: 1000}
def fallback(cls, q, lvl):      # quest odds and ends
    return {1: 1000, 2: 4000, 3: 20000, 4: 100000}[q]

out, seen_name = [], {}
for r in rows('select entry,class,subclass,name,Quality,Flags,BuyPrice,SellPrice,InventoryType,AllowableClass,ItemLevel,'
              'stackable,maxcount,Bonding,RequiredHonorRank,Duration,startquest from item_template order by entry'):
    e, cls, sub = int(r[0]), int(r[1]), int(r[2]); name = r[3]
    q, flags, buy, sell, inv, ac, lvl, stack, uniq, bond, rank, dur, starts = map(int, r[4:])
    if e in removed or (e in crafted and e not in ALSO) or e not in found or bond not in (0, 2, 3) or rank or q not in (1, 2, 3, 4): continue
    if ac != -1 and not ac & 1: continue
    if flags & 4: continue                                   # chests and junkboxes
    use = (1 if e in reagent else 0) | (2 if e in quest else 0)
    if cls in (2, 4):
        if bond != 2 or q < 3 or (cls == 2 and sub == 19): continue
        cat = ({17: TWO}.get(inv, RANGED if sub in (2, 3, 16, 18) else ONE)) if cls == 2 else SLOT.get(inv)
        if cat is None: print('no slot', e, name, inv); continue
        pack = 1
    else:
        if e in always and e not in ALSO: continue
        if q == 2 and (cls in (1, 9) or not use): continue
        if name.startswith('Craftsman\'s Writ') or name.startswith('Pledge of Loyalty'): continue
        cat = None
        if cls == 9: cat = RECIPE
        elif cls == 1: cat = BAG
        elif e in PETS: cat = PET
        elif name.startswith('Scroll of ') or e in FOODS: cat = FOOD
        elif not use or cls in (6, 11, 13): continue
        elif cls == 0 and not buy and not sell: continue     # Love is in the Air
        elif e in ALSO: cat = ALSO[e]
        elif e in FIXED: cat = FIXED[e]
        elif cls == 7 and sub == 9: cat = HERB
        elif cls == 12 or (not use & 1): cat = QUEST
        else: cat = next((c for c, w in WORDS if re.search(w, name)), None)
        if cat is None: cat = PARTS if cls in (0, 5, 7, 15) and not re.search(r' of (Beasts|Elementals|Portals|Warlords)$', name) else QUEST
        pack = 20 if stack > 1 else 1
        if uniq: pack = min(pack, uniq)
    price = buy
    if price == 0 or (sell > 0 and price / sell > 5): price = sell * (4 if q == 1 else 5)
    price = price * {1: 1, 2: 2, 3: 4, 4: 8}[q] or NOPRICE.get(e) or fallback(cls, q, lvl)
    out.append((e, cat, price, pack, use, name, q))

# one of each: the same name twice (old copies of an item) keeps the one used in a recipe or quest, then the dearer
best = {}
for o in out:
    k = (o[5], o[1])
    if k not in best or (o[4], o[2]) > (best[k][4], best[k][2]): best[k] = o
dropped = [o for o in out if best[(o[5], o[1])] is not o]
out = sorted(best.values(), key=lambda o: (o[1], o[0]))
with open(OUT, 'w', newline='\n') as f:
    f.write('-- The auction house sells one of each (build_auction.py). price: one piece in copper, before Zelda.AuctionPriceRate.\n')
    f.write('DROP TABLE IF EXISTS `zelda_auction_item`;\n')
    f.write('CREATE TABLE `zelda_auction_item` (`entry` INT UNSIGNED NOT NULL PRIMARY KEY, `cat` TINYINT UNSIGNED NOT NULL, `price` INT UNSIGNED NOT NULL, `pack` SMALLINT UNSIGNED NOT NULL, `use` TINYINT UNSIGNED NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8;\n')
    for i in range(0, len(out), 100):
        f.write('INSERT INTO `zelda_auction_item` (`entry`, `cat`, `price`, `pack`, `use`) VALUES\n' +
                ',\n'.join('(%d, %d, %d, %d, %d)' % o[:5] for o in out[i:i + 100]) + ';\n')
if '-v' in sys.argv:
    from itertools import groupby
    for c, g in groupby(out, key=lambda o: o[1]):
        g = list(g); print('==', c, len(g)); print('; '.join(f'{o[5]}{"*" * (o[6] - 1)}{"" if o[3] == 20 else "(" + str(o[3]) + ")"} {o[2]}' for o in g) if c > 20 else '')
    print('dropped', [(o[0], o[5]) for o in dropped])
print(len(out), 'things,', sum(o[1] < 20 for o in out), 'gear, highest pack', max(o[2] * o[3] for o in out), max(out, key=lambda o: o[2] * o[3])[5])
