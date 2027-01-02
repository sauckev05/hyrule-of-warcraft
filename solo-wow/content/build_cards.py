#!/usr/bin/env python3
"""Zelda of Warcraft: the 72 Darkmoon cards (user, 2026-12-27). Reads the names, icons and symbols of
solo-wow/tools/moon_duel/cards.js and writes package/addons/ZeldaHUD/carddata.lua, the pictures media/card_*.tga (our own
drawings) and zelda-sql/095_darkmoon_cards.sql: who carries the common cards, the professor on the building days, and the old
Darkmoon cards, decks and trinket quests taken out. Needs the world database: build_cards.py <socket> <db>."""
import json, os, struct, subprocess, sys, io
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, '..'); T = os.path.join(ROOT, 'tools')
SOCK, DB = sys.argv[1:3]
rows = lambda q: [l.split('\t') for l in subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '--batch', '-e', q], capture_output=True, text=True, check=True).stdout.splitlines()]
js = open(os.path.join(T, 'moon_duel', 'cards.js'), encoding='utf8').read()
K = json.loads(subprocess.run(['node', '-e', js + ';console.log(JSON.stringify(HUNT.map(k=>({k,name:INFO[k].name,c:INFO[k].c,l:INFO[k].l,art:ART[k],cards:(INFO[k].cards||[]).map(x=>x.split("|"))}))))'], capture_output=True, text=True, check=True).stdout)
DOES = {
    'practice': 'No power. The professor lends you these for the numbers you miss.', 'beasts': 'No power, but it hits harder than other common cards.',
    'wild': 'Heals your creatures next to it by 2.', 'warlords': 'Hits 1 harder for each of your creatures next to it.',
    'elementals': 'The enemies it hits cannot hit back.', 'portals': 'Comes in early: the moon can be up to 2 lower than its number.',
    'undead': 'The first time it is beaten, it gets up again with half its life.', 'dragons': 'Hits all 8 squares around it. The ones at the corners cannot hit back.',
    'demons': 'Hits twice.', 'heroes': 'Fits any moon, and hits all 8 squares around him. Only one in a deck.'}
WHERE = {'practice': '', 'beasts': 'Some enemies carry it.', 'wild': 'Some enemies carry it.', 'warlords': 'Sold by a vendor somewhere in the world.', 'elementals': 'Sold by a vendor somewhere in the world.',
         'portals': 'In a hidden Darkmoon chest.', 'undead': 'In a hidden Darkmoon chest.', 'dragons': 'Won from a card player out in the world.', 'demons': 'Won from a card player out in the world.',
         'heroes': 'Beat the last enemy of a dungeon for the strongest heroes, and a ghost may rise.'}
# the common cards: the professor's hint, and who carries the card (a condition on creature_template)
FAM = lambda n, *no: 'family = %d' % n
COMMON = {
    'beasts': [
        ('Tusks that dig up every farmer\u2019s field.', FAM(5)), ('They sing to the moon, and never alone.', FAM(1)), ('It looks like a log, until you step into the water.', FAM(6)),
        ('Big paws, long whiskers, and no love for visitors.', FAM(2)), ('They run on two legs and open doors with one claw.', FAM(11)),
        ('He beats his chest where the jungle is thickest.', FAM(9)), ('It has feathers, but it was born from the desert and the storm.', FAM(27)), ('He eats honey and fish, and sleeps all winter.', FAM(4))],
    'wild': [
        ('Men with tusks grow walls of these around their homes.', "name rlike '^(Razormane|Bristleback|Razorfen|Death\u2019s Head|Death.s Head) '"),
        ('Bears that walk on two legs brew it for their sick.', "name rlike '^(Gnarlpine|Blackwood|Foulweald|Thistlefur|Deadwood|Winterfall) '"),
        ('In the swamps, the weeds pull back.', "name rlike '^(Withervine|Bloodpetal|Tangled Horror|Fen (Creeper|Dweller|Lord)|Constrictor Vine|.*Lasher$)' and name not like '%Tail%' and name not like 'Mannoroc%'"),
        ('Small trees that walk, near a tree as big as a city.', "name rlike '^Timberling'"),
        ('Half owl, half bear, and always looking up at night.', "name rlike '(Moonkin|Owlbeast)'"),
        ('Who asks who, all night long?', FAM(26)),
        ('Old trees that forgot their friends.', "name rlike '^(Withered|Charred|Blackened|Crazed|Vengeful) (Ancient|Protector)$'"),
        ('The ghosts of a drowned city still count them.', "name rlike '^Highborne '")]}
# the hints for the cards sold by vendors and won from the card players (build_card_players.py puts them in the world)
FOUND = {}
for f in ('card_shops.json', 'card_players.json'):
    for r in sorted(json.load(open(os.path.join(H, f), encoding='utf8')), key=lambda r: r['rank']): FOUND.setdefault(r['kind'], []).append(r['hint'])
from build_card_chests import HINTS as CHEST_HINTS         # and for the hidden chests
FOUND.update(CHEST_HINTS)
# the heroes' ghosts (zelda_ghosts.cpp, build_ghosts.py)
FOUND['heroes'] = [
    'He rode with a white wolf and led his clan through the snow.',
    'His axe sang. Listen for it where the satyrs made a garden ugly.',
    'He carried a black hammer and led a whole Horde.',
    'The first paladin. He waits behind a liar who wears red and white.',
    'His sword burned the undead. His own son betrayed him.',
    'The Lion of old Stormwind. His sword broke, but his men won.',
    'He gave up his eyes to hunt demons.',
    'The last Guardian. Some people still see his raven.']
carriers = {}
for kind, at in (('beasts', 1), ('wild', 2)):
    for n, (hint, cond) in enumerate(COMMON[kind], 1):
        got = rows(f"select t.Entry,t.Name,t.MinLevel,t.MaxLevel,count(*) from creature_template t join creature c on c.id=t.Entry where ({cond}) and t.CreatureType<>8 and t.MaxLevel>1 and c.map in (0,1) and t.Faction not in (35) group by t.Entry")
        assert got, (kind, n); card = (at - 1) * 8 + n
        for g in got: carriers.setdefault(int(g[0]), card)
        lv = sorted(int(g[2]) for g in got); print('%-9s %d %-18s %3d kinds, %4d in the world, levels %d to %s  %s' % (kind, n, K[at]['cards'][n - 1][0], len(got), sum(int(g[4]) for g in got), lv[0], max(int(g[3]) for g in got), ', '.join(g[1] for g in got[:4])))
q = lambda s: '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\u2019', "'") + '"'
hx = lambda c: '{ %.3f, %.3f, %.3f }' % tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
o = ['-- The Darkmoon cards (written by solo-wow/content/build_cards.py, change it there): the kinds 0 to 9 and their eight cards.',
     '-- A card\'s number for the server is (kind - 1) * 8 + its rank.', 'ZeldaCardData = {']
for i, k in enumerate(K):
    o.append(f'\t[{i}] = {{ name = {q(k["name"])}, art = "card_{k["k"]}", colour = {hx(k["c"])},\n\t\tdoes = {q(DOES[k["k"]])},\n\t\twhere = {q(WHERE[k["k"]])},')
    if i: o.append('\t\tcards = { ' + ', '.join(f'{{ {q(a)}, {q(b)} }}' for a, b in k['cards']) + ' },')
    hints = [h for h, _ in COMMON[k['k']]] if k['k'] in COMMON else FOUND.get(k['k'])
    if hints: assert len(hints) == 8; o.append('\t\thints = {\n' + ''.join(f'\t\t\t{q(h)},\n' for h in hints) + '\t\t},')
    o.append('\t},')
open(os.path.join(ROOT, 'package/addons/ZeldaHUD/carddata.lua'), 'w', newline='\n').write('\n'.join(o) + '\n}\n')

# the pictures: 32-bit tga, drawn large and made small
from PIL import Image
import cairosvg
def tga(name, svg, size):
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=size * 4, output_height=size * 4))).convert('RGBA').resize((size, size), Image.LANCZOS)
    r, g, b, a = im.split(); px = Image.merge('RGBA', (b, g, r, a)).transpose(Image.FLIP_TOP_BOTTOM).tobytes()
    open(os.path.join(ROOT, 'package/addons/ZeldaHUD/media', name + '.tga'), 'wb').write(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, size, size, 32, 8) + px)
S = lambda body, box='0 0 100 100': f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{body}</svg>'
for k in K:
    tga('card_' + k['k'], S(f'<circle cx="50" cy="50" r="48" fill="#000"/><circle cx="50" cy="50" r="45" fill="{k["c"]}"/><g transform="translate(17 17) scale(.66)" fill="{k["l"]}">{k["art"]}</g>'), 64)
tga('card_moon', S('<circle cx="50" cy="50" r="48" fill="#f7ecc3"/><path d="M50 2a48 48 0 010 96 60 60 0 000-96z" fill="#e2cf98"/><g fill="#dcc68c"><circle cx="20" cy="30" r="6"/><circle cx="76" cy="76" r="8"/><circle cx="18" cy="68" r="4"/></g>'), 128)
tga('card_dot', S('<circle cx="50" cy="50" r="49" fill="#000"/><circle cx="50" cy="50" r="43" fill="#f7ecc3"/>'), 32)
tga('card_sword', S('<path d="M0-13l4 5v10h5v4H2v7h-4v-7h-7V2h5V-8z" fill="#fff"/>', '-14 -14 28 28'), 32)
tga('card_heart', S('<path d="M0 11C-18-2-10-13 0-6 10-13 18-2 0 11z" fill="#fff"/>', '-14 -14 28 28'), 32)

# the world: old cards 19227.. of the four old decks, the decks themselves, and the trinkets' quests
OLD = [19227] + list(range(19230, 19237)) + list(range(19258, 19266)) + list(range(19268, 19276)) + [19276] + list(range(19278, 19285)); DECKS = [19228, 19257, 19267, 19277]; assert len(OLD) == 32
all_ = ','.join(map(str, OLD + DECKS)); s = ['-- Zelda of Warcraft: the Darkmoon cards (generated by build_cards.py)', '-- Applied by the server at startup; safe to apply again.',
    'CREATE TABLE IF NOT EXISTS `zelda_card_drop` (`entry` INT UNSIGNED NOT NULL PRIMARY KEY, `card` TINYINT UNSIGNED NOT NULL) ENGINE=MyISAM DEFAULT CHARSET=utf8 COMMENT=\'Zelda of Warcraft: enemies that carry a common card\';',
    'DELETE FROM `zelda_card_drop`;', 'INSERT INTO `zelda_card_drop` (`entry`,`card`) VALUES ' + ','.join(f'({e},{c})' for e, c in sorted(carriers.items())) + ';',
    '-- the old cards leave the auction house and every drop; the professor takes the ones the hero has',
    f'DELETE FROM `zelda_auction_item` WHERE `entry` IN ({all_});']
for t in ('creature', 'reference', 'gameobject', 'item', 'pickpocketing', 'fishing', 'skinning', 'mail', 'disenchant'):
    s.append(f'DELETE FROM `{t}_loot_template` WHERE `mincountOrRef` > 0 AND `item` IN ({all_});')
s += ['DELETE FROM `creature_questrelation` WHERE `quest` IN (7907,7927,7928,7929);', 'DELETE FROM `creature_involvedrelation` WHERE `quest` IN (7907,7927,7928,7929);',
      f'UPDATE `item_template` SET `startquest` = 0 WHERE `entry` IN ({",".join(map(str, DECKS))});']
# the professor: at his stall when the Faire is open (guid 144016, event 4), and walking about the building site the other days
G = 9104101; PATH = [(-9561.0, 103.6, 4000), (-9566.0, 99.0, 9000), (-9560.0, 106.5, 0), (-9552.0, 106.5, 6000), (-9545.0, 105.0, 11000), (-9545.5, 113.0, 9000), (-9553.5, 110.0, 0)]
s += [f'DELETE FROM `creature` WHERE `guid` = {G};', f'DELETE FROM `creature_movement` WHERE `Id` = {G};', f'DELETE FROM `game_event_creature` WHERE `guid` = {G};']
cols = [r[0] for r in rows('describe creature')]; sel = ','.join({'guid': str(G), 'MovementType': '2', 'spawndist': '0', 'spawntimesecsmin': '30', 'spawntimesecsmax': '30'}.get(c, f'`{c}`') for c in cols)
s += [f'INSERT INTO `creature` ({",".join(f"`{c}`" for c in cols)}) SELECT {sel} FROM `creature` WHERE `guid` = 144016;', f'INSERT INTO `game_event_creature` (`guid`,`event`) VALUES ({G},-4);',
      'INSERT INTO `creature_movement` (`Id`,`Point`,`PositionX`,`PositionY`,`PositionZ`,`Orientation`,`WaitTime`,`ScriptId`) VALUES ' + ','.join(f'({G},{i},{x},{y},59.0,100,{w},0)' for i, (x, y, w) in enumerate(PATH, 1)) + ';']
open(os.path.join(H, 'zelda-sql', '095_darkmoon_cards.sql'), 'w', newline='\n', encoding='utf8').write('\n'.join(s) + '\n'); print(len(carriers), 'enemies carry a card')
import math
near = [(n, float(x), float(y)) for n, x, y in rows('select t.name,o.position_x,o.position_y from game_event_gameobject g join gameobject o on o.guid=g.guid join gameobject_template t on t.entry=o.id where g.event in (23,26)')]
for i, (x, y, _) in enumerate(PATH):
    a, b = (x, y), PATH[(i + 1) % len(PATH)][:2]; L = math.dist(a, b)
    d = sorted((math.dist((a[0] + (b[0] - a[0]) * t / 20, a[1] + (b[1] - a[1]) * t / 20), (px, py)), n) for t in range(21) for n, px, py in near)[0]; print('leg', i + 1, 'length %.1f, nearest thing %.1f yards: %s' % (L, d[0], d[1]))
