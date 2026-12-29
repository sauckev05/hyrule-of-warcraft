"""Concept: the hidden Darkmoon chest, closed and open (user, 2026-12-29: happy with a dark purple chest, gold edges, the moon on the lid).
render_chest.py <out.png> [samples] [scale%]. The shape and the opening are the game's own (TreasureChest01), painted by hand. Needs /tmp/wmo."""
import math, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(H, '../card_table_render/render_table.py')).read(); exec(src[:src.index('wood, dark =')].replace("os.path.dirname(os.path.abspath(__file__))", 'H'))
S.render.resolution_x, S.render.resolution_y = 1400, 820; b.inputs[0].default_value = (.03, .035, .075, 1)
f0 = '/tmp/mount/TreasureChest01.npz'; q = m2x.find('TreasureChest01'); m2x.extract(q, f0); M = m2anim.M2(q); F0 = np.load(f0)['F']; REST = M.pose(147, .5)
def shellmat():                                             # purple with gold bands, drawn sharp from where a point sits on the closed chest (u: from the middle, v: height)
    m = mat((.115, .03, .23), .42, noise=.45, scale=14); nt = m.node_tree; p = nt.nodes['Principled BSDF']; col = p.inputs['Base Color'].links[0].from_socket; N, L = nt.nodes.new, nt.links.new
    uv = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeUVMap').outputs[0], uv.inputs[0]); U, Vv = uv.outputs[0], uv.outputs[1]
    def op(k, a, c):
        q = N('ShaderNodeMath'); q.operation = k
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]
    near = lambda v, c, w: op('LESS_THAN', op('ABSOLUTE', op('SUBTRACT', v, c), 0), w)
    def area(g): return op('MAXIMUM', op('MAXIMUM', near(U, .24, .055 + g), op('GREATER_THAN', U, .775 - g)), op('MAXIMUM', near(Vv, .61, .055 + g), op('LESS_THAN', Vv, .05 + g)))
    gold, edge = area(0), area(.012)
    for f, c in ((edge, (.02, .01, .04, 1)), (gold, (.86, .55, .15, 1))):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(f, x.inputs[0]); L(col, x.inputs[6]); x.inputs[7].default_value = c; col = x.outputs[2]
    L(col, p.inputs['Base Color']); L(op('MULTIPLY', gold, .9), p.inputs['Metallic']); L(op('SUBTRACT', .46, op('MULTIPLY', gold, .15)), p.inputs['Roughness']); return m
shell = shellmat()
def chest(clip, x, y, o):
    A = np.concatenate([REST, M.pose(clip, .5)], 1); T = F0; moves = np.linalg.norm(M.pose(149, .5) - REST, axis=1)[F0].mean(1) > .05
    for _ in range(4):
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel(); n = len(T); mid = len(A) + inv
        A = np.concatenate([A, (A[u[:, 0]] + A[u[:, 1]]) / 2]); a, c, d = mid[:n], mid[n:2 * n], mid[2 * n:]
        T = np.concatenate([np.stack(k, 1) for k in ((T[:, 0], a, d), (a, T[:, 1], c), (d, c, T[:, 2]), (a, c, d))]); moves = np.tile(moves, 4)
    r = A[T, :3].mean(1); p = A[T, 3:]; nr = np.cross(A[T[:, 1], :3] - A[T[:, 0], :3], A[T[:, 2], :3] - A[T[:, 0], :3]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-12
    ay = abs(r[:, 1]); lid = moves; under = lid & (nr[:, 2] < -.2); rim = under & ((ay > .60) | (abs(r[:, 0]) > .42) | (r[:, 2] < .66)); inside = np.where(lid, under & ~rim, (nr[:, 0] * r[:, 0] + nr[:, 1] * r[:, 1] < 0) & (r[:, 2] > .08) & (abs(r[:, 0]) < .52) & (ay < .74))
    P = put(A[:, 3:], x, y, 0, o); mesh(P, T, [shell, velvet, goldm], np.where(rim, 2, inside.astype(int)), np.c_[abs(A[:, 1]), 1 - A[:, 2]])
    return lambda V: put(np.asarray(V, float), x, y, 0, o)
goldm = mat((.86, .55, .15), .31, .9); velvet, black = mat((.20, .03, .30), .95, noise=.2, scale=20), mat((.02, .01, .04), .6)
glow, pale = mat((.62, .32, 1.), emit=6), mat((1., .80, .42), .3, .5, 1.1)
def moon(R=.17, n=48):                                      # the Darkmoon crescent, in its own plane
    o_ = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(math.radians(48), math.radians(312), n)]; cx, r = .42 * R, .80 * R; a0 = math.atan2(o_[0][1], o_[0][0] - cx); return o_ + [(cx + r * math.cos(t), r * math.sin(t)) for t in np.linspace(a0, 2 * math.pi - a0, n)]
def crest(at, c, side, up, R, m, thick=.03):                # a raised moon on a plate
    c, side, up = (np.asarray(v, float) for v in (c, side, up)); out = np.cross(side, up); n = 48
    D = [(1.32 * R * math.cos(t), 1.32 * R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    mesh(at([c + s * side + t * up + k * out for k in (0, .02) for s, t in D]), [tuple(range(40, 80))] + [(j, (j + 1) % 40, 40 + (j + 1) % 40, 40 + j) for j in range(40)], [black])
    D = moon(R, n); V = [c + s * side + t * up + k * out for k in (.02, .02 + thick) for s, t in D]; N = 2 * n; mesh(at(V), [(N + k, N + k + 1, N + n + k + 1, N + n + k) for k in range(n - 1)] + [(k, k + 1, N + k + 1, N + k) for k in range(N - 1) if k != n - 1], [m])
# closed on the left, open on the right
C1 = chest(147, -1.35, 0, -math.pi / 2 + .32); C2 = chest(149, 1.35, .15, -math.pi / 2 - .30)
up = np.array([-.24, 0, .21]); up /= np.linalg.norm(up); mid = np.array([.50, 0, .86]) + np.cross((0, 1, 0), up) * .045   # the lid's front slope
crest(C1, mid, (0, 1, 0), up, .155, pale)
B0, B1 = REST, M.pose(149, .5); lidv = np.where((REST[:, 2] > .66))[0]; X0 = np.c_[B0[lidv], np.ones(len(lidv))]; Q = np.linalg.lstsq(X0, B1[lidv], rcond=None)[0]; opened = lambda V: C2(np.c_[np.asarray(V, float), np.ones(len(V))] @ Q); crest(opened, mid, (0, 1, 0), up, .155, pale)
# in the open one: the light, and a card standing up in it
Z = C2([(0, 0, .30)])[0]; o = -.30
def card(cx, cy, cz, w, hgt, tilt):
    for g, m, y in ((1., mat((.24, .52, 1.), .4, emit=.6), 0), (.88, mat((.10, .05, .22), .5), -.006)):
        V = [(cx + s * w * g * math.cos(o), cy + s * w * g * math.sin(o) + y, cz + t * hgt * g) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; mesh(V, [(0, 1, 2, 3)], [m])
    D = moon(w * .55); mesh([(cx + s * math.cos(o), cy + s * math.sin(o) - .014, cz + t + hgt * .1) for s, t in D], [(k, k + 1, 48 + k + 1, 48 + k) for k in range(47)], [glow])
card(Z[0], Z[1] - .05, 1.02, .17, .25, 0)
for c_, pw in ((Z, 60), (Z + (0, -.1, .55), 26)): l = bpy.data.lights.new('l', 'POINT'); l.energy = pw; l.color = (.60, .30, 1); l.shadow_soft_size = .15; u = bpy.data.objects.new('l', l); u.location = c_; bpy.context.collection.objects.link(u)
rng = np.random.default_rng(5)
def star(p_, r_): V = [np.array(p_) + r_ * np.array(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.6), (0, 0, -1.6))]; mesh(V, [(4, 0, 2), (4, 2, 1), (4, 1, 3), (4, 3, 0), (5, 2, 0), (5, 1, 2), (5, 3, 1), (5, 0, 3)], [glow])
for _ in range(26): a, d = rng.uniform(0, 6.28), rng.uniform(.1, .6); star((Z[0] + d * math.cos(a), Z[1] + d * .6 * math.sin(a), rng.uniform(.75, 2.0)), rng.uniform(.006, .016))
for _ in range(14): a, d = rng.uniform(0, 6.28), rng.uniform(.75, 1.1); star((-1.35 + d * math.cos(a), d * .8 * math.sin(a), rng.uniform(.08, 1.45)), rng.uniform(.005, .012))
# a dark corner: a stone floor and rough rock behind
G = 120; gx, gy = np.linspace(-6, 6, G), np.linspace(-5, 5, G); hh = lambda x, y: .03 * math.sin(x * 2.1 + y) + .02 * math.sin(y * 3.3 - x)
mesh([(x, y, hh(x, y) - .02) for y in gy for x in gx], [(j * G + i, j * G + i + 1, (j + 1) * G + i + 1, (j + 1) * G + i) for j in range(G - 1) for i in range(G - 1)], [mat((.10, .095, .10), .9, noise=.5, scale=1.6)], smooth=True)
wz = np.linspace(-.3, 5, 70); rock = lambda x, z: 1.9 + .35 * math.sin(x * 1.3 + z * .7) + .22 * math.sin(x * 3.1 - z * 2.3) + .10 * math.sin(x * 7 + z * 5) + .02 * x * x
mesh([(x, rock(x, z), z) for z in wz for x in gx], [(j * G + i, j * G + i + 1, (j + 1) * G + i + 1, (j + 1) * G + i) for j in range(69) for i in range(G - 1)], [mat((.115, .10, .115), .95, noise=.6, scale=2.2)])
for x, y, r_ in ((-3.1, .9, .55), (3.2, 1.0, .6), (0, 1.45, .42), (-2.75, -.6, .22), (2.95, -.75, .2), (.05, -.25, .13)):
    u_, v_ = np.linspace(0, math.pi, 12), np.linspace(0, 2 * math.pi, 18, endpoint=False); V = [(x + r_ * (1 + rng.uniform(-.13, .13)) * math.sin(a) * math.cos(t), y + r_ * (1 + rng.uniform(-.13, .13)) * math.sin(a) * math.sin(t), r_ * .55 + r_ * .8 * math.cos(a)) for a in u_ for t in v_]; mesh(V, [(i * 18 + j, i * 18 + (j + 1) % 18, (i + 1) * 18 + (j + 1) % 18, (i + 1) * 18 + j) for i in range(11) for j in range(18)], [mat((.12, .11, .12), .95, noise=.5, scale=3)])
def light(p, e, c, r=.3): l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; q = bpy.data.objects.new('l', l); q.location = p; bpy.context.collection.objects.link(q)
light((-3.4, -4.2, 3.4), 330, (1, .80, .58), .8); light((2.8, -4.6, 3.6), 210, (1, .84, .66), .8); light((0, -1.5, 4.5), 120, (.5, .55, 1), 1); light((-1.35, -1.0, .25), 7, (.6, .3, 1), .3)
c = bpy.data.cameras.new('c'); c.lens = 46; o_ = bpy.data.objects.new('c', c); o_.location = (0, -5.6, 2.15); o_.rotation_euler = (Vector((0, 0, .80)) - o_.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o_); S.camera = o_
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
