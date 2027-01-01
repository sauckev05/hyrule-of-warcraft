#!/usr/bin/env python3
"""The Darkmoon cards as pictures, with the look of the addon's window (ZeldaHUD/cards.lua, Card): for the card that flies up out of a chest.
build_card_faces.py <out folder> [card ...]: <card>.png (256x352) and back.png. Needs the client's interface.MPQ (M) and lua5.1. Made with Blizzard's icons: never commit the output."""
import io, json, math, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'tools'))
import mpq
from PIL import Image, ImageDraw, ImageFont, ImageFilter
M = os.environ.get('WOW_DATA', '/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data'); A = os.path.join(H, '../package/addons/ZeldaHUD'); W, HT = 256, 352
RARE = {1: (232, 227, 217), 2: (64, 209, 64), 3: (74, 156, 255), 4: (179, 80, 240), 5: (255, 140, 30)}
def cards():
    lua = f'''table.getn = table.getn or function(t) return #t end; math.mod = math.mod or math.fmod; dofile("{A}/carddata.lua"); dofile("{A}/cardgame.lua")
    for k = 1, 9 do for r = 1, 8 do local c, h, l = ZeldaCardData[k].cards[r], ZeldaCardGame.Stats(k, r); h, l = ZeldaCardGame.Stats(k, r); print(table.concat({{ (k-1)*8+r, r, ZeldaCardGame.RARITY[k], ZeldaCardData[k].art, c[1], c[2], h, l }}, "\\t")) end end'''
    return [l.split('\t') for l in subprocess.run(['lua5.1', '-e', lua], capture_output=True, text=True, check=True).stdout.splitlines()]
_open = {}
def icon(name):
    for a in ('patch-Z.MPQ', 'patch-2.MPQ', 'patch.MPQ', 'interface.MPQ'):
        p = os.path.join(M, a)
        if not os.path.exists(p): continue
        if a not in _open: _open[a] = mpq.Archive(p)
        d = _open[a].read('Interface\\Icons\\%s.blp' % name)
        if d: return Image.open(io.BytesIO(d)).convert('RGB')
    raise SystemExit('no icon ' + name)
def font(n): return ImageFont.truetype(os.environ.get('CARD_FONT', '/tmp/dw/ui/FRIZQT__.TTF'), n)
def pic(name, n): return Image.open(f'{A}/media/{name}.tga').convert('RGBA').resize((n, n), Image.LANCZOS)
def face(c):
    n, rank, rare, sign, name, ic, hit, life = c; edge = RARE[int(rare)]; S = 2; w, h = W * S, HT * S
    im = Image.new('RGBA', (w, h), edge + (255,)); d = ImageDraw.Draw(im); b = 7 * S; d.rectangle((b, b, w - b - 1, h - b - 1), fill=(27, 23, 19))
    d.rectangle((b, b, w - b - 1, h - b - 1), outline=(8, 6, 10), width=2 * S); aw = w - 2 * b - 4 * S; i = icon(ic); k = i.width; i = i.crop((int(k * .06), int(k * .06), int(k * .94), int(k * .94)))
    im.paste(i.resize((aw, aw), Image.LANCZOS), (b + 2 * S, b + 2 * S)); y = b + 2 * S + aw; q = 62 * S
    im.alpha_composite(pic('card_dot', q), (b + 6 * S, b + 6 * S)); d.text((b + 6 * S + q / 2, b + 6 * S + q / 2), rank, font=font(44 * S), fill=(51, 33, 71), anchor='mm'); im.alpha_composite(pic(sign, q), (w - b - 6 * S - q, b + 6 * S))
    f = 30 * S
    while d.textlength(name, font=font(f)) > w - 2 * b - 10 * S: f -= S
    d.text((w / 2, y + 21 * S), name, font=font(f), fill=(255, 255, 255), anchor='mm', stroke_width=S, stroke_fill=(0, 0, 0)); y += 42 * S; bw = (w - 2 * b - 14 * S) // 2; bh = h - b - 5 * S - y
    for x, col, p, v in ((b + 5 * S, (156, 41, 28), 'card_sword', hit), (w - b - 5 * S - bw, (43, 115, 51), 'card_heart', life)):
        d.rectangle((x, y, x + bw, y + bh), fill=col); q = bh - 6 * S; im.alpha_composite(pic(p, q), (x + 10 * S, y + 3 * S)); d.text((x + bw * .66, y + bh / 2), v, font=font(34 * S), fill=(255, 255, 255), anchor='mm', stroke_width=S, stroke_fill=(0, 0, 0))
    return im.convert('RGB').resize((W, HT), Image.LANCZOS)
def back():                                                 # dark purple, a gold line, the Darkmoon crescent
    S = 2; w, h = W * S, HT * S; im = Image.new('RGB', (w, h), (219, 140, 40)); d = ImageDraw.Draw(im); b = 7 * S; d.rectangle((b, b, w - b, h - b), fill=(38, 12, 66)); e = 20 * S; d.rectangle((e, e, w - e, h - e), outline=(190, 130, 50), width=3 * S)
    for a in range(0, 360, 15): r0, r1 = 82 * S, (91 if a % 45 else 100) * S; t = math.radians(a); d.line((w / 2 + r0 * math.cos(t), h / 2 + r0 * math.sin(t), w / 2 + r1 * math.cos(t), h / 2 + r1 * math.sin(t)), fill=(190, 130, 50), width=3 * S)
    m = Image.new('L', (w, h), 0); q = ImageDraw.Draw(m); R = 74 * S; q.ellipse((w / 2 - R, h / 2 - R, w / 2 + R, h / 2 + R), fill=255); r = .8 * R; cx = w / 2 + .42 * R; q.ellipse((cx - r, h / 2 - r, cx + r, h / 2 + r), fill=0)
    im.paste((255, 205, 110), mask=m); return im.resize((W, HT), Image.LANCZOS)
if __name__ == '__main__':
    O = sys.argv[1]; os.makedirs(O, exist_ok=True); want = set(sys.argv[2:])
    for c in cards():
        if not want or c[0] in want: face(c).save(f'{O}/{c[0]}.png')
    back().save(f'{O}/back.png')
