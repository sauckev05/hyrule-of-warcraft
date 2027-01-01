#!/usr/bin/env python3
"""The Darkmoon card that flies up out of a hidden chest (user, 2026-12-31: "Yes, I want that", picture approved): one small model per card, written from nothing.
It comes up turning, stands in the air with its face to the front (+x), floats, and shrinks away. Sparkles rise with it.
  build_card_models.py <faces folder> <out folder> [kinds, default 5 6 9 = portals, undead, heroes]   -> DarkmoonCard<number>.m2/.blp and DarkmoonCardBack.blp, for World\\Generic\\ActiveDoodads\\Zelda\\
The faces come from build_card_faces.py. NEVER commit what it writes (Blizzard's icons)."""
import io, math, os, struct, sys
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(H, 'valemont/textures.py')).read(); exec(s[s.index('def blp('):s.index('def src_path(')])
FACES, OUT = sys.argv[1:3]; KINDS = [int(k) for k in sys.argv[3:]] or [5, 6, 9]; DIR = 'World\\Generic\\ActiveDoodads\\Zelda\\'; os.makedirs(OUT, exist_ok=True)
HGT = 1.0; WID = HGT * 256 / 352; LAST = 5600                          # the card in yards; the whole show in ms
UP, TOP, TURNED = 1700, 1.70, 1900                                     # it is up after UP ms, its foot at TOP yards; the turning ends at TURNED
ease = lambda t: 1 - (1 - min(1, max(0, t))) ** 3
def track(times, keys, fmt, put, interp=1):                            # one sequence: all its keys
    return struct.pack('<hhIIIIII', interp, -1, 1, put(struct.pack('<II', 0, len(times) - 1)), len(times), put(struct.pack('<%dI' % len(times), *times)), len(keys), put(b''.join(struct.pack(fmt, *k) for k in keys)))
NONE = struct.pack('<hhIIIIII', 0, -1, 0, 0, 0, 0, 0, 0)
rng = np.random.default_rng(3); STARS = [dict(a=rng.uniform(0, 2 * math.pi), r=rng.uniform(.15, .62), s=rng.uniform(.012, .030), z0=rng.uniform(.3, .8), z1=rng.uniform(1.6, 3.1), t0=int(rng.uniform(0, 2600)), life=int(rng.uniform(900, 1900))) for _ in range(26)]
def model(n):
    b = bytearray(0x144)
    def put(d):
        while len(b) % 16: b.append(0)
        o = len(b); b.extend(d); return o
    # ---- the corners: two pictures back to back, then the sparkles (eight-sided, each on its own bone)
    V, F = [], []
    def corner(p, nr, uv, bone): V.append(struct.pack('<3f4B4B3f4f', *p, 255, 0, 0, 0, bone, 0, 0, 0, *nr, *uv, 0, 0))
    for side, y in ((1, 1), (-1, -1)):                                 # seen from +x, the left of the picture is at -y
        for u, w in ((0, 0), (1, 0), (1, 1), (0, 1)): corner((side * .008, y * (u - .5) * WID, (w - .5) * HGT), (side, 0, 0), (.004 + .992 * u, .996 - .992 * w), 0)
        k = len(V) - 4; F.append([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    st = []
    for i, q in enumerate(STARS):
        k = len(V)
        for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.7), (0, 0, -1.7)): corner([c * q['s'] for c in v], [c / max(1, abs(v[2])) for c in v], (.5, .5), i + 1)
        st += [(k + a, k + c, k + d) for a, c, d in ((4, 0, 2), (4, 2, 1), (4, 1, 3), (4, 3, 0), (5, 2, 0), (5, 1, 2), (5, 3, 1), (5, 0, 3))]
    F.append(st); nv = len(V); T = [c for part in F for f in part for c in f]
    # ---- the bones
    ts = list(range(0, LAST + 1, 50)); zc = lambda t: .45 + (TOP + HGT / 2 - .45) * ease(t / UP) + (.035 * math.sin((t - UP) / 1000 * 2.4) if t > UP else 0)
    turn = lambda t: -4 * math.pi * (1 - ease(t / TURNED)); size = lambda t: (.2 + .8 * ease(t / 900)) if t < 5150 else max(.001, 1.0 - ((t - 5150) / 400) ** 2)
    bones = [(track(ts, [(0, 0, zc(t)) for t in ts], '<3f', put), track(ts, [(0, 0, math.sin(turn(t) / 2), math.cos(turn(t) / 2)) for t in ts], '<4f', put), track(ts, [(size(t),) * 3 for t in ts], '<3f', put))]
    for q in STARS:
        t0, t1 = q['t0'], q['t0'] + q['life']; k = sorted({0, t0, t0 + 200, (t0 + t1) // 2, t1, LAST}); at = lambda t: (q['r'] * math.cos(q['a'] + t / 2200), q['r'] * math.sin(q['a'] + t / 2200), q['z0'] + (q['z1'] - q['z0']) * ease((t - t0) / (t1 - t0)) ** .8)
        big = lambda t: 1.0 if t0 < t < t1 else .001
        bones.append((track(k, [at(min(max(t, t0), t1)) for t in k], '<3f', put), NONE, track(k, [(big(t),) * 3 for t in k], '<3f', put)))
    bb = b''.join(struct.pack('<iIhH', -1, 0x200, -1, 0) + a + c + d + struct.pack('<3f', 0, 0, 0) for a, c, d in bones)
    box = (-.7, -.7, .2, .7, .7, 3.3); head = lambda o, n_, data: struct.pack_into('<II', b, o, n_, put(data) if n_ else 0)
    struct.pack_into('<4sI', b, 0, b'MD20', 256); name = f'DarkmoonCard{n}'.encode() + b'\0'; head(8, len(name), name)
    head(0x1C, 1, struct.pack('<HHIIfIhHIII6ffhH', 0, 0, 0, LAST, 0, 1, 32767, 0, 0, 0, 0, *box, 1.8, -1, 0))       # flag 1: once, then it holds
    head(0x24, 1, struct.pack('<h', 0)); head(0x2C, 226, b''.join(struct.pack('<HH', 0, 0 if i == 0 else 0) for i in range(226))); head(0x34, len(bones), bb); head(0x3C, 27, struct.pack('<27h', *[-1] * 27)); head(0x44, nv, b''.join(V))
    # ---- what is drawn: front, back, sparkles
    nb = len(bones); ids, tri = put(struct.pack('<%dH' % nv, *range(nv))), put(struct.pack('<%dH' % len(T), *T)); pr = put(b''.join(struct.pack('<4B', 0 if k < 8 else 1 + (k - 8) // 6, 0, 0, 0) for k in range(nv))); subs = tex = b''; v0 = t0 = 0
    for k, (c, part, bs, bn) in enumerate(((4, F[0], 0, 1), (4, F[1], 0, 1), (nv - 8, F[2], 0, nb))):
        subs += struct.pack('<10H3f', k, 0, v0, c, t0, len(part) * 3, bn, bs, 1, 0, 0, 0, 1.5); tex += struct.pack('<12H', 0, 0, k, k, 0xFFFF, 0, 0, 1, min(k, 1), 0, 0, 0); v0 += c; t0 += len(part) * 3
    head(0x4C, 1, struct.pack('<11I', nv, ids, len(T), tri, nv, pr, 3, put(subs), 3, put(tex), nb))
    files = [(DIR + f'DarkmoonCard{n}.blp').encode() + b'\0', (DIR + 'DarkmoonCardBack.blp').encode() + b'\0']; head(0x5C, 2, b''.join(struct.pack('<4I', 0, 0, len(f), put(f)) for f in files))
    head(0x64, 1, track([0], [(32767,)], '<h', put, 0)); head(0x7C, 1, struct.pack('<h', 0)); head(0x84, 1, struct.pack('<HH', 5, 0)); head(0x8C, nb, struct.pack('<%dH' % nb, *range(nb)))      # unlit, both sides, solid
    head(0x94, 2, struct.pack('<2H', 0, 1)); head(0x9C, 1, struct.pack('<h', 0)); head(0xA4, 1, struct.pack('<h', 0)); head(0xAC, 1, struct.pack('<h', -1)); struct.pack_into('<7f', b, 0xB4, *box, 1.8); struct.pack_into('<7f', b, 0xD0, *[0] * 7)
    return bytes(b)
for k in KINDS:
    for r in range(1, 9):
        n = (k - 1) * 8 + r; open(f'{OUT}/DarkmoonCard{n}.m2', 'wb').write(model(n)); open(f'{OUT}/DarkmoonCard{n}.blp', 'wb').write(blp(Image.open(f'{FACES}/{n}.png').convert('RGB').resize((256, 256), Image.LANCZOS)))
bk = Image.open(f'{FACES}/back.png').convert('RGB').resize((256, 256), Image.LANCZOS); open(f'{OUT}/DarkmoonCardBack.blp', 'wb').write(blp(bk)); print(len(KINDS) * 8, 'cards,', len(model(33)), 'bytes each')
