#!/usr/bin/env python3
"""Zelda of Warcraft: the shadow arrow and shadow knife that archers and throwers wind up instead of the shadow ball
(user, 2026-12-24; approved concept solo-wow/tools/trail_render/render_trails.py).

Shadow Shot's own missile, Spells\\BlackShot_Missile.m2 (from the player's model.MPQ), is only a purple glow: a ribbon and
four particle emitters, no geometry. This keeps all of that and puts a solid arrow, or knife, inside it: a dark violet
core and a soft additive violet shell a little larger. +X is the flight's direction, as in every missile model.

    shadow_shots.py <SoloCraft Data folder> <patch-Z.MPQ in> <patch-Z.MPQ out>
adds Spells\\ZeldaShadowArrow.m2, Spells\\ZeldaShadowKnife.m2, Spells\\ZeldaShadowShot.blp and SpellVisualEffectName rows
2603 / 2604 (SpellVisuals 7906 / 7907, build_mastery MISSILE_VISUALS, point at them)."""
import math, os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'content')]
import mpq

TEX = b'Spells\\ZeldaShadowShot.blp'
ARROW, KNIFE = (2603, 'Zelda Shadow Arrow', 'Spells\\ZeldaShadowArrow'), (2604, 'Zelda Shadow Knife', 'Spells\\ZeldaShadowKnife')
SHELL = 0.045           # the glow shell stands this far off the core
CORE_U, EDGE_U, GLOW_U = 0.125, 0.375, 0.75     # the texture's columns


def prism(ring_a, ring_b, ua=CORE_U, ub=CORE_U, caps=True):
    """A solid between two rings of (x, y, z) with the same count: flat faces, [(pos, normal, u)], tris."""
    V, T = [], []
    def face(ps, us):
        a, b, c = ps[0], ps[1], ps[2]
        n = cross(sub(b, a), sub(c, a)); L = math.sqrt(sum(x * x for x in n)) or 1.0
        base = len(V)
        V.extend((p, tuple(x / L for x in n), u) for p, u in zip(ps, us))
        T.extend((base, base + k, base + k + 1) for k in range(1, len(ps) - 1))
    k = len(ring_a)
    for i in range(k):
        j = (i + 1) % k
        face([ring_a[i], ring_a[j], ring_b[j], ring_b[i]], [ua, ua, ub, ub])
    if caps:
        face(list(reversed(ring_a)), [ua] * k); face(list(ring_b), [ub] * k)
    return V, T


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def ring(x, r, n=6): return [(x, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def box(x, y, z): return [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)]


def join(parts):
    V, T = [], []
    for v, t in parts:
        b = len(V); V += v; T += [tuple(i + b for i in q) for q in t]
    return V, T


def grow(p, by, centre_y=0.0):
    """a ring's points pushed `by` away from the axis"""
    out = []
    for x, y, z in p:
        r = math.hypot(y, z) or 1e-6
        out.append((x, y * (r + by) / r, z * (r + by) / r))
    return out


def arrow(by=0.0, glow=False):
    g = lambda p: grow(p, by)
    u = (GLOW_U,) * 2 if glow else (CORE_U, CORE_U)
    tip = (GLOW_U,) * 2 if glow else (CORE_U, EDGE_U)
    parts = [prism(g(ring(-0.85, 0.035)), g(ring(0.62, 0.035)), *u)]
    head = lambda x, w: [(x, w, 0), (x, 0, w * 0.45), (x, -w, 0), (x, 0, -w * 0.45)]
    parts.append(prism(g(head(0.55, 0.17)), g(head(1.0 + by, 0.004)), *tip))
    for a in (0, 2 * math.pi / 3, 4 * math.pi / 3):                     # three fletches
        def at(x, r, s):
            c, d = math.cos(a), math.sin(a); t = 0.008 + by * 0.5
            return (x, r * c - s * t * d, r * d + s * t * c)
        parts.append(prism([at(-0.95 - by, .15 + by, -1), at(-0.95 - by, .15 + by, 1), at(-0.80, .03, 1), at(-0.80, .03, -1)],
                           [at(-0.62, .15 + by, -1), at(-0.62, .15 + by, 1), at(-0.42 + by, .03, 1), at(-0.42 + by, .03, -1)],
                           *((GLOW_U,) * 2 if glow else (EDGE_U, EDGE_U))))
    return join(parts)


def knife(by=0.0, glow=False):
    g = lambda p: grow(p, by)
    c, e = (GLOW_U, GLOW_U) if glow else (CORE_U, EDGE_U)
    blade = lambda x, w, t: [(x, w, 0), (x, 0, t), (x, -w, 0), (x, 0, -t)]
    return join([prism(g(ring(-0.62, 0.05)), g(ring(-0.18, 0.045)), c, c),                    # grip
                 prism(g(box(-0.18, 0.17, 0.045)), g(box(-0.12, 0.17, 0.045)), e, e),         # guard
                 prism(g(blade(-0.12, 0.10, 0.035)), g(blade(0.45, 0.115, 0.035)), c, c),      # blade
                 prism(g(blade(0.45, 0.115, 0.035)), g(blade(0.85 + by, 0.004, 0.002)), c, e)])


def build(src, mesh):
    d = bytearray(src)
    assert d[:4] == b'MD20' and struct.unpack_from('<I', d, 4)[0] == 256
    assert struct.unpack_from('<I', d, 0x44)[0] == 0, 'geometry already there'
    (cv, ct), (gv, gt) = mesh(), mesh(SHELL, True)
    verts = cv + gv; tris = ct + [tuple(i + len(cv) for i in t) for t in gt]

    def append(blob):
        while len(d) % 16: d.append(0)
        off = len(d); d.extend(blob); return off
    BONE = 5                                                            # the static one
    vb = b''.join(struct.pack('<3f4B4B3f2f2f', *p, 255, 0, 0, 0, BONE, 0, 0, 0, *n, u, 0.5, 0, 0) for p, n, u in verts)
    struct.pack_into('<II', d, 0x44, len(verts), append(vb))
    # textures: theirs, then ours
    nt, ot = struct.unpack_from('<II', d, 0x5c)
    old = bytes(d[ot:ot + 16 * nt]); name = append(TEX + b'\0')
    struct.pack_into('<II', d, 0x5c, nt + 1, append(old + struct.pack('<4I', 0, 0, len(TEX) + 1, name)))
    # one opaque transparency track, the render flags (theirs; the core: unlit, two-sided; the shell: added, no depth write)
    rng, tim, val = append(bytes(8)), append(bytes(4)), append(struct.pack('<h', 0x7fff))
    struct.pack_into('<II', d, 0x64, 1, append(struct.pack('<hhIIIIII', 0, -1, 0, rng, 1, tim, 1, val)))
    nf, of = struct.unpack_from('<II', d, 0x84)
    flags = bytes(d[of:of + 4 * nf]) + struct.pack('<4H', 0x05, 0, 0x15, 4)
    struct.pack_into('<II', d, 0x84, nf + 2, append(flags))
    for head, data in ((0x8c, struct.pack('<4H', BONE, 0, 0, 0)), (0x94, struct.pack('<H', nt)), (0x9c, struct.pack('<h', 0)),
                       (0xa4, struct.pack('<H', 0)), (0xac, struct.pack('<h', -1))):
        struct.pack_into('<II', d, head, 1, append(data))
    ids = append(struct.pack('<%dH' % len(verts), *range(len(verts))))
    idx = append(struct.pack('<%dH' % (3 * len(tris)), *[i for t in tris for i in t]))
    props = append(bytes(4 * len(verts)))
    s = lambda k, vs, vc, is_, ic: struct.pack('<10H3f', k, 0, vs, vc, is_, ic, 1, 0, 1, BONE, 0, 0, 0)
    subs = append(s(0, 0, len(cv), 0, 3 * len(ct)) + s(0, len(cv), len(gv), 3 * len(ct), 3 * len(gt)))
    b = lambda k: struct.pack('<BBHHHhHHHHHHH', 16, 0, 0, k, k, -1, nf + k, 0, 1, 0, 0, 0, 0)
    batches = append(b(0) + b(1))
    nv, ov = struct.unpack_from('<II', d, 0x4c)
    for i in range(nv):
        struct.pack_into('<10I', d, ov + 44 * i, len(verts), ids, 3 * len(tris), idx, len(verts), props, 2, subs, 2, batches)
    lo = [min(v[0][k] for v in verts) for k in range(3)]; hi = [max(v[0][k] for v in verts) for k in range(3)]
    struct.pack_into('<6ff', d, 0xb4, *lo, *hi, 1.1)
    return bytes(d)


def texture():
    """64x64 in columns: the dark violet core, its lighter edge, the shell's violet"""
    from PIL import Image
    from scarlet_horse import blp_raw1_alpha
    im = Image.new('RGBA', (64, 64))
    for x in range(64):
        c = (44, 16, 74) if x < 16 else (150, 92, 240) if x < 32 else (96, 40, 176)
        for y in range(64): im.putpixel((x, y), (*c, 255 if x < 32 else 130))
    return blp_raw1_alpha(im)


if __name__ == '__main__':
    from build_mastery import read_dbc, write_dbc, add_string
    data, src, out = sys.argv[1:4]
    a = mpq.Archive(src)
    files = {n: a.read(n) for n in a.read('(listfile)').decode('latin1').replace('\r', '').split('\n') if n and n != '(listfile)'}
    shot = mpq.Archive(os.path.join(data, 'model.MPQ')).read('Spells\\BlackShot_Missile.m2')
    files[ARROW[2] + '.m2'] = build(shot, arrow); files[KNIFE[2] + '.m2'] = build(shot, knife)
    files[TEX.decode()] = texture()
    dbc = 'DBFilesClient\\SpellVisualEffectName.dbc'
    tmp = os.path.join(tempfile.mkdtemp(), 'e.dbc')
    open(tmp, 'wb').write(files.get(dbc) or mpq.Archive(os.path.join(data, 'dbc.MPQ')).read(dbc))
    f, rows, strings = read_dbc(tmp)
    rows = [r for r in rows if r[0] not in (ARROW[0], KNIFE[0])]
    for i, name, path in (ARROW, KNIFE):
        rows.append([i, add_string(strings, name), add_string(strings, path + '.mdx'), 0, 0x3f800000])
    files[dbc] = write_dbc(f, rows, strings)
    mpq.write_archive(out, files)
    print(out, len(files), 'files')
