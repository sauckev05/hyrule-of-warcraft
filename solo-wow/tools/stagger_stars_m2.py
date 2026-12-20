#!/usr/bin/env python3
"""Zelda of Warcraft: the stagger mark - three yellow stars circling over a staggered enemy's head (step 5,
approved option "B. Circling stars", render solo-wow/tools/stagger_render/render_stagger_icon.py).

Built from the player's own Interface\\Buttons\\TalkToMe.m2 (the gold quest "!", interface.MPQ), so it keeps
that marker's whole rig, look and seating: the YellowOrange64 gradient body (submesh 0, opaque unlit) and the
soft white additive shell (submesh 1), the one bone and its two bob sequences (anim 0 low, anim 190 raised).
What changes:
  - the geometry: three five-point stars on a ring round the bone's vertical axis, each two thick star prisms
    crossed at right angles so it reads as a star from any side (the body), and the same a little larger as the
    glow shell;
  - the bone gets a rotation track: a third of a turn per bob loop, so with three stars the loop is seamless
    (about one full turn every 4.6 s);
  - the bounding box.
Written as Interface\\Buttons\\ZeldaStaggerStars.m2 for patch-Z; the Zelda client (Benilla, quest_markers)
seats it over every unit wearing STAGGER_DOWN (40069).

    stagger_stars_m2.py <TalkToMe.m2> <out ZeldaStaggerStars.m2>
"""
import math
import struct
import sys

# Sizes (2026-12-20, after the first test: too small to read on a golem): each star about as tall as the "!"
# (0.6), the ring 0.9 across. Was RING 0.30, HEIGHT 0.46, OUTER/INNER 0.105/0.045, DEPTH 0.035.
RING = 0.45          # the stars' ring radius
HEIGHT = 0.40        # star centres above the seat (the Zelda client seats this mark over the unit's height)
OUTER, INNER = 0.20, 0.085
DEPTH = 0.06         # prism thickness
SHELL = 1.18         # the glow shell, this much larger
TILT = (0.0, 0.10, -0.08)   # a little life: each star's own lean (radians)
V_TOP, V_BOTTOM = 0.10, 0.75  # the gradient texture's rows, as the "!" maps them


def star_mesh(angle, face, scale, tilt):
    """One star prism on the ring at `angle`, its face towards `face`: (verts [(pos, normal, uv)], tris)."""
    cx, cy = RING * math.cos(angle), RING * math.sin(angle)
    out = (math.cos(face), math.sin(face), 0.0)              # the face normal
    side = (-math.sin(face), math.cos(face), 0.0)            # across the face
    rim = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5 + tilt
        r = (OUTER if k % 2 == 0 else INNER) * scale
        rim.append((r * math.cos(a), r * math.sin(a)))       # (across, up)

    def place(u, w, d):
        return (cx + side[0] * u + out[0] * d, cy + side[1] * u + out[1] * d, HEIGHT + w)

    def uv(w):
        t = (w + OUTER * scale) / (2 * OUTER * scale)        # 0 bottom .. 1 top
        return (0.5, V_BOTTOM + (V_TOP - V_BOTTOM) * t)

    verts, tris = [], []
    half = DEPTH * scale / 2
    for d, n in ((half, out), (-half, tuple(-c for c in out))):
        base = len(verts)
        verts.append((place(0, 0, d * 1.6), n, uv(0)))       # the centre a little proud: a domed face
        for u, w in rim:
            verts.append((place(u, w, d), n, uv(w)))
        for k in range(10):
            a, b = base + 1 + k, base + 1 + (k + 1) % 10
            tris.append((base, a, b) if d > 0 else (base, b, a))
    for k in range(10):                                       # the sides
        f0, f1 = 1 + k, 1 + (k + 1) % 10
        b0, b1 = 12 + k, 12 + (k + 1) % 10
        tris += [(f0, b0, b1), (f0, b1, f1)]
    return verts, tris


def stars(scale):
    verts, tris = [], []
    for i in range(3):
        # each star twice, crossed (facing out and facing along the ring), so it reads as a star from any side
        for face in (0.0, math.pi / 2):
            angle = 2 * math.pi * i / 3
            v, t = star_mesh(angle, angle + face, scale, TILT[i])
            base = len(verts)
            verts += v
            tris += [(a + base, b + base, c + base) for a, b, c in t]
    return verts, tris


def build(src):
    d = bytearray(src)
    assert d[:4] == b'MD20' and struct.unpack_from('<I', d, 4)[0] == 256
    body_v, body_t = stars(1.0)
    shell_v, shell_t = stars(SHELL)
    verts = body_v + shell_v
    tris = body_t + [(a + len(body_v), b + len(body_v), c + len(body_v)) for a, b, c in shell_t]

    def append(blob, align=16):
        while len(d) % align:
            d.append(0)
        off = len(d)
        d.extend(blob)
        return off

    # vertices (48 bytes: pos, weights, bones, normal, uv, uv2), all on bone 0
    vb = bytearray()
    for (p, n, (u, v)) in verts:
        vb += struct.pack('<3f4B4B3f2f2f', *p, 255, 0, 0, 0, 0, 0, 0, 0, *n, u, v, 0.0, 0.0)
    struct.pack_into('<II', d, 0x44, len(verts), append(vb))

    # the four LOD views all draw the same: view-local list = the global list
    ids = append(struct.pack('<%dH' % len(verts), *range(len(verts))))
    idx = append(struct.pack('<%dH' % (3 * len(tris)), *[i for t in tris for i in t]))
    props = append(bytes(4 * len(verts)))
    nviews, views = struct.unpack_from('<II', d, 0x4c)
    sn, so = struct.unpack_from('<II', d, views + 24)
    subs = bytearray(d[so:so + 32 * sn])
    assert sn == 2
    nb, nt = len(body_v), 3 * len(body_t)
    for k, (vs, vc, is_, ic) in enumerate(((0, nb, 0, nt), (nb, len(shell_v), nt, 3 * len(shell_t)))):
        struct.pack_into('<4H', subs, 32 * k + 4, vs, vc, is_, ic)
        struct.pack_into('<3f', subs, 32 * k + 20, 0.0, 0.0, HEIGHT)
    subs_off = append(bytes(subs))
    for i in range(nviews):
        v = views + 44 * i
        struct.pack_into('<6I', d, v, len(verts), ids, 3 * len(tris), idx, len(verts), props)
        struct.pack_into('<II', d, v + 24, 2, subs_off)     # batches (v + 32) stay: same submeshes

    # the bone's rotation: a third of a turn per bob loop, on both sequences' clocks
    bone = struct.unpack_from('<II', d, 0x34)[1]
    tr = bone + 12
    _, _, rn, ro, tn, to, _, _ = struct.unpack_from('<hhIIIIII', d, tr)
    ranges = [struct.unpack_from('<II', d, ro + 8 * j) for j in range(rn)]
    times = list(struct.unpack_from('<%dI' % tn, d, to))
    keys = []
    for lo, hi in ranges:
        t0, t1 = times[lo], times[hi]
        for j in range(lo, hi + 1):
            a = (2 * math.pi / 3) * (times[j] - t0) / (t1 - t0)
            keys.append((0.0, 0.0, math.sin(a / 2), math.cos(a / 2)))
    r_ranges = append(struct.pack('<%dI' % (2 * rn), *[x for r in ranges for x in r]))
    r_times = append(struct.pack('<%dI' % tn, *times))
    r_keys = append(b''.join(struct.pack('<4f', *q) for q in keys))
    struct.pack_into('<hhIIIIII', d, bone + 12 + 28, 1, -1, rn, r_ranges, tn, r_times, len(keys), r_keys)

    # bounds: the ring, and the raised bob
    reach = RING + OUTER * SHELL + DEPTH
    lo_z, hi_z = HEIGHT - OUTER * SHELL, HEIGHT + OUTER * SHELL + 0.52
    struct.pack_into('<6ff', d, 0xb4, -reach, -reach, lo_z, reach, reach, hi_z, math.hypot(reach, hi_z))
    return bytes(d)


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    data = build(open(src, 'rb').read())
    open(out, 'wb').write(data)
    print(out, len(data))
