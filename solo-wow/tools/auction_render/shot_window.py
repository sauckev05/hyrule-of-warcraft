"""The real addon window without the game: feeds ZeldaHUD/auction.lua the server's lines (made here from the local world
database the same way ZeldaCommands.cpp does) and draws what the client's interface engine lays out.
  shot_window.py <mariadb socket> <db> <ui dir with FRIZQT, FrameXML files> <addon_shot binary> <out dir> <steps file>"""
import ast, os, struct, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageChops
from fontTools.ttLib import TTFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
from mpq import Archive
SOCK, DB, UI, BIN, OUT, STEPS = sys.argv[1:7]; WHAT = sys.argv[7] if len(sys.argv) > 7 else 'auction'
ADDON = ','.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../package/addons/ZeldaHUD', f) for f in ['widgets.lua'] + (['carddata.lua', 'cardgame.lua', 'cardplayers.lua', 'cardchampions.lua'] if WHAT == 'cards' else []) + [w + '.lua' for w in (WHAT + os.environ.get('ALSO', '')).split(',')])
DATA = '/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
ARCH = [Archive(DATA + n) for n in ('patch-Z.MPQ', 'patch-2.MPQ', 'dbc.MPQ', 'interface.MPQ')]
def chain(p):
    for a in ARCH:
        try:
            d = a.read(p)
            if d: return d
        except Exception: pass
def rows(sql): return [l.split('\t') for l in subprocess.run(['mariadb', '-S', SOCK, DB, '-N', '--batch', '-e', sql], capture_output=True, text=True, check=True).stdout.splitlines()]
f = TTFont(UI + '/FRIZQT__.TTF'); up = f['head'].unitsPerEm; cm = f.getBestCmap(); hm = f['hmtx']
open(OUT + '/adv.tsv', 'w').write(''.join('%d\t%f\n' % (c, hm[g][0] / up) for c, g in cm.items()))
d = chain('DBFilesClient\\ItemDisplayInfo.dbc'); n, nf, rs, ss = struct.unpack('<4I', d[4:20]); st = 20 + n * rs
def S(o): return d[st + o:d.index(b'\0', st + o)].decode('latin1')
icon = {}
for i in range(n):
    v = struct.unpack_from('<%dI' % nf, d, 20 + i * rs); icon[v[0]] = S(v[5])
q = rows('select a.entry,a.cat,a.price,a.pack,a.use,i.name,i.Quality,i.RequiredLevel,i.class,i.armor,i.delay,'
         'i.dmg_min1+i.dmg_max1+i.dmg_min2+i.dmg_max2,i.displayid,i.spellid_1 from zelda_auction_item a join item_template i on i.entry=a.entry order by a.cat,a.entry')
SOLD = {4306: 2100, 10285: 700}
with open(OUT + '/items.tsv', 'w') as t:
    for r in q: t.write('\t'.join([r[0], r[5], r[6], icon.get(int(r[12]), ''), 'Has a special effect that shows here in the game.' if int(r[1]) < 20 and r[13] != '0' else '']) + '\n')
lines = ['say ZAUCTION:B:3600']; cur = ''
for r in q:
    val = int(float(r[11]) * 5000 / int(r[10]) + .5) if r[8] == '2' and r[10] != '0' else int(r[9])
    one = '^'.join(map(str, (r[0], r[1], r[6], r[7], val, int(r[2]) * int(r[3]) * 10, r[3], SOLD.get(int(r[0]), 0), r[4], r[5])))
    if cur and len(cur) + len(one) > 1400: lines.append('say ' + cur); cur = ''
    cur += ('~' if cur else 'ZAUCTION:L:') + one
lines += ['say ' + cur, 'say ZAUCTION:E:']
if WHAT == 'shop':
    # one vendor's things (VENDOR), and the sections ZeldaShop.cpp gives them (SECTION: a python expression on the row)
    V = os.environ['VENDOR']; own = 'select item,maxcount from npc_vendor where entry=%s union select v.item,v.maxcount from npc_vendor_template v join creature_template c on c.VendorTemplateId=v.entry where c.Entry=%s' % (V, V)
    G = {13: 1, 21: 1, 22: 1, 17: 2, 15: 3, 25: 3, 26: 3, 14: 4, 1: 5, 3: 6, 5: 7, 20: 7, 9: 8, 10: 9, 6: 10, 7: 11, 8: 12, 16: 13, 2: 14, 11: 15, 12: 16, 4: 17, 19: 17, 23: 18}
    lines = []; one = []
    with open(OUT + '/vendor.tsv', 'w') as t, open(OUT + '/items.tsv', 'w') as u:
        for e, left, name, q, lv, dis, price, pack, stack, c, sc, inv in rows('select v.item,v.maxcount,i.name,i.Quality,i.RequiredLevel,i.displayid,i.BuyPrice,i.BuyCount,i.stackable,i.class,i.subclass,i.InventoryType from (%s) v join item_template i on i.entry=v.item' % own):
            t.write('\t'.join([e, name, icon.get(int(dis), ''), price, pack, '-1' if left == '0' else left, stack]) + '\n'); u.write('\t'.join([e, name, q, icon.get(int(dis), ''), 'Restores 1050 to 1750 health.' if 'ealing' in name else '']) + '\n')
            sec = G.get(int(inv), 31) if c in '24' else {'6': 25, '1': 26, '11': 26, '9': 27, '7': 29}.get(c, 20 if 'otion' in name else 22 if 'ater' in name or 'Milk' in name or 'Juice' in name or 'Nectar' in name or 'Dew' in name else 21)
            one.append(f'{e}^{sec}^{lv}^{q}')
        t.write('0\tScarlet Kris\tINV_Weapon_ShortBlade_12\t45210\t1\t-1\t1\n')
    lines = ['say ZSHOP:O:' + os.environ.get('TRADES', ''), 'say ZSHOP:I:' + '~'.join(one), 'merchant ' + OUT + '/vendor.tsv' + (' repair' if os.environ.get('REPAIR') else '')]
if WHAT == 'professions':
    # the lines ZeldaProfessions.cpp sends, for Blacksmithing (164) or whatever SKILL is
    SKILL = int(os.environ.get('SKILL', 164)); KNOW = set(os.environ.get('KNOW', '').split(',')); waived = {(a, b) for a, b in rows('select spell,item from zelda_waived_reagent')}
    ex = ','.join(f's.Reagent{i},s.ReagentCount{i}' for i in range(1, 9)); used = set(); items = {}
    lines = [f'say ZPROF:B:{SKILL}^{os.environ.get("VALUE", 285)}^300^' + {164: 'Blacksmithing', 333: 'Enchanting', 171: 'Alchemy', 202: 'Engineering', 197: 'Outfitting'}.get(SKILL, '?')]; cur = ''
    for r in rows(f"select r.spell,r.cat,r.need,r.how,r.cost,ifnull(p.Quality,1),r.chance,r.continent,r.x,r.y,r.who,r.place,r.zone,s.Effect1,s.EffectItemType1,s.EffectBasePoints1+1,s.SpellName,{ex} from zelda_recipe r join spell_template s on s.Id=r.spell left join item_template p on p.entry=r.paper where r.skill={SKILL} order by r.cat,r.need,r.spell"):
        mats = [(r[17 + 2 * k], r[18 + 2 * k]) for k in range(8) if r[17 + 2 * k] not in ('0', '-1') and (r[0], r[17 + 2 * k]) not in waived]; used |= {m for m, _ in mats}
        it = rows(f'select name,Quality,RequiredLevel,displayid from item_template where entry={r[14]}')[0] if r[13] == '24' else None
        known = r[3] == '0' or r[0] in KNOW or (r[3] == '1' and int(r[2]) % 3 == 0) or (r[3] in '34' and int(r[2]) % 2 == 1)
        one = '^'.join(map(str, (r[0], r[1], r[2], r[3], r[4], int(known), it[1] if it else r[5], it[2] if it else 0, 0, r[14] if it else 0, r[15] if it else 1, r[6], r[7], r[8], r[9], r[10], r[11], r[12], 0, ','.join(f'{a}:{b}' for a, b in mats), it[0] if it else r[16])))
        if it: items[r[14]] = it
        if cur and len(cur) + len(one) > 1400: lines.append('say ' + cur); cur = ''
        cur += ('~' if cur else 'ZPROF:L:') + one
    lines += ['say ' + cur, 'say ZPROF:H:' + ','.join(f'{m}:{(int(m) * 7) % 45}' for m in sorted(used)), 'say ZPROF:E:']
    for m in used: items[m] = rows(f'select name,Quality,RequiredLevel,displayid from item_template where entry={m}')[0]
    with open(OUT + '/items.tsv', 'w') as t:
        for e, x in items.items(): t.write('\t'.join([e, x[0], x[1], icon.get(int(x[3]), ''), '']) + '\n')
steps = open(STEPS).read().replace('LIST\n', '\n'.join(lines) + '\n')
open(OUT + '/steps.txt', 'w').write(steps)
p = subprocess.run([BIN, UI, OUT + '/adv.tsv', OUT + '/items.tsv', ADDON, OUT + '/steps.txt', OUT + '/shot_'], capture_output=True, text=True)
print(p.stdout[-6000:], p.stderr[-1500:])
K = 1.5; cache = {}
def blp(path):
    if path not in cache:
        import io
        if '\\AddOns\\ZeldaHUD\\' in path:                   # our own pictures
            cache[path] = Image.open(os.path.join(HERE, '../../package/addons/ZeldaHUD', path.split('ZeldaHUD\\')[1].replace('\\', '/') + '.tga')).convert('RGBA')
            return cache[path]
        b = chain(path if path.lower().endswith('.blp') else path + '.blp')
        cache[path] = Image.open(io.BytesIO(b)).convert('RGBA') if b else None
        if not b: print('no picture', path)
    return cache[path]
fonts = {}
for line in steps.splitlines():
    if not line.startswith('shot '): continue
    name = line[5:]; im = Image.new('RGBA', (int(1365 * K), int(768 * K)), (62, 74, 60, 255))
    for l in open(f'{OUT}/shot_{name}.tsv', encoding='utf8'):
        p = l.rstrip('\n').split('\t'); x0, y0, x1, y1, al = map(float, p[:5]); clip = p[5]; kind = p[6]
        if kind == 'other' or x1 <= x0 and kind == 'tex': continue
        box = [x0 * K, (768 - y0) * K, x1 * K, (768 - y1) * K]
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); col = ast.literal_eval(p[8])
        if kind == 'tex':
            w, h = max(1, round(box[2] - box[0])), max(1, round(box[3] - box[1]))
            if p[7]:
                t = blp(p[7])
                if t is None: continue
                if p[9]:
                    l_, r_, t_, b_ = ast.literal_eval(p[9]); t = t.crop((round(l_ * t.width), round(t_ * t.height), round(r_ * t.width), round(b_ * t.height)))
                t = t.resize((w, h)); t = ImageChops.multiply(t, Image.new('RGBA', t.size, tuple(int(min(1, c) * 255) for c in col)))
                if al < 1: t.putalpha(t.getchannel('A').point(lambda v: int(v * al)))
            else: t = Image.new('RGBA', (w, h), tuple(int(c * 255) for c in col[:3]) + (int(col[3] * al * 255),))
            lay.paste(t, (round(box[0]), round(box[1])))
        else:
            size = float(p[10]); ft = fonts.setdefault(size, ImageFont.truetype(UI + '/FRIZQT__.TTF', round(size * K))); dr = ImageDraw.Draw(lay)
            W = box[2] - box[0] if box[3] - box[1] > size * 1.7 * K else 1e9; out = []; cur = ''
            for w in p[7].split(' '):
                nx = (cur + ' ' + w).strip()
                if cur and dr.textlength(nx, ft) > W + 3: out.append(cur); cur = w
                else: cur = nx
            W = box[2] - box[0]; out.append(cur); lh = size * 1.1 * K; y = (box[1] + box[3]) / 2 - lh * len(out) / 2
            for o in out:
                tw = dr.textlength(o, ft); x = {'Left': box[0], 'Right': box[2] - tw}.get(p[9], (box[0] + box[2] - tw) / 2)
                dr.text((x + 1, y + 1), o, (0, 0, 0, 255), ft); dr.text((x, y), o, tuple(int(c * 255) for c in col[:3]) + (int(255 * al),), ft); y += lh
        if clip:
            c = list(map(float, clip.split(','))); m = Image.new('L', im.size, 0)
            ImageDraw.Draw(m).rectangle([c[0] * K, (768 - c[1]) * K, c[2] * K, (768 - c[3]) * K], fill=255); lay.putalpha(ImageChops.multiply(lay.getchannel('A'), m))
        im = Image.alpha_composite(im, lay)
    im.convert('RGB').save(f'{OUT}/{name}.png')
