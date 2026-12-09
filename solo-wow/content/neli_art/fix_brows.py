# Lay Neli's brows back on her forehead in every animation, on a built model (no art workspace needed).
#   python3 fix_brows.py <in.m2> <out.m2>
# The brows are rigid pieces on their own bones. build_m2.py's brow_fit could fail (a ray missing the forehead, or hair
# over it in the court look) and left them standing up to 10 cm off her face. Here every brow key is redone: the brow
# keeps where it moved across the face (its up/down, tilt and draw-in), each point is laid back on the face's own surface
# (ray along the face's forward axis, or the nearest point where the ray misses) at LIFT above it, and the brow is
# refitted rigidly to those points (Kabsch) and lifted so no point sinks below LIFT.
import bpy, sys, os, numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m2io
LIFT = 0.0007                                   # brows above the skin (yards); the eye rim's skin stops 14.5 mm from the eye

def tex_of(m, s): return m['textures'][m['tex_lookup'][s['unit'][8]]]['name']

def main(src, dst):
    m = m2io.load(src); V = m['verts']
    face = [s for s in m['subs'] if tex_of(m, s).lower().endswith('_face.blp') and m['render_flags'][s['unit'][5]][1] == 0][0]
    fv = V[face['v0']:face['v0'] + face['vn']]['p'].astype(float)
    bvh = BVHTree.FromPolygons([tuple(p) for p in fv], [tuple(int(x) for x in t) for t in face['tris']])
    def surf(y, z, x_hint):
        h = bvh.ray_cast(Vector((0.5, y, z)), Vector((-1, 0, 0)))
        if h[0] is not None and abs(h[0].x - x_hint) < 0.01: return h[0].x      # the forehead itself (not the back of the head
                                                                                    # through a gap the court hair covers)
        loc, nrm, _, _ = bvh.find_nearest(Vector((x_hint, y, z))); return loc.x
    for s in m['subs']:
        if 'brow' not in tex_of(m, s).lower(): continue
        P = V[s['v0']:s['v0'] + s['vn']]['p'].astype(float)[::2]; bi = int(V[s['v0']]['j'][0]); bn = m['bones'][bi]; piv = np.array(bn['pivot'])
        for si in range(len(m['seqs'])):
            T = dict(bn['T']['seq'][si]); R = dict(bn['R']['seq'][si])
            times = sorted(set(T) | set(R))
            if not times: times = [0]
            def at(d, t, dflt):
                if not d: return np.array(dflt, float)
                ks = sorted(d)
                if t <= ks[0]: return np.array(d[ks[0]], float)
                if t >= ks[-1]: return np.array(d[ks[-1]], float)
                for a, b in zip(ks, ks[1:]):
                    if a <= t <= b:
                        u = (t - a) / max(1e-9, b - a); va, vb = np.array(d[a], float), np.array(d[b], float)
                        if len(va) == 4:
                            if va @ vb < 0: vb = -vb
                            q = va + (vb - va) * u; return q / np.linalg.norm(q)
                        return va + (vb - va) * u
            # what each key means on the face: the brow centre's move up/down and in (dy, dz) and its tilt (about the forward
            # axis). Keys build_m2 broke (the brow thrown centimetres off) are filled in from the good keys round them.
            c = P.mean(0); prm = []
            # how each brow point sits over the skin at rest (the skin nearest it: the face has folds, so no ray from the front)
            def near_x(px, y, z): return bvh.find_nearest(Vector((px, y, z)))[0].x
            GAP0 = np.array([px - near_x(px, py, pz) for px, py, pz in P]); GAP0 = np.maximum(GAP0, LIFT * 0.5)
            for t in times:
                tt = at(T, t, (0, 0, 0)); rr = at(R, t, (0, 0, 0, 1)); Rm0 = np.array(Quaternion((rr[3], rr[0], rr[1], rr[2])).to_matrix())
                c2 = Rm0 @ (c - piv) + piv + tt; ey = Rm0 @ np.array([0, 1.0, 0]); tilt = float(np.arctan2(ey[2], ey[1]))
                bad = abs(c2[0] - c[0]) > 0.004 or abs(c2[1] - c[1]) > 0.004 or abs(c2[2] - c[2]) > 0.004 or abs(tilt) > np.radians(25)
                prm.append((t, c2[1] - c[1], c2[2] - c[2], tilt, bad))
            good = [(t, dy, dz, tl) for t, dy, dz, tl, b in prm if not b]; nbad = sum(1 for x in prm if x[4])
            def fill(t):
                if not good: return 0.0, 0.0, 0.0
                ts = [g[0] for g in good]
                if t <= ts[0]: return good[0][1:]
                if t >= ts[-1]: return good[-1][1:]
                for g0, g1 in zip(good, good[1:]):
                    if g0[0] <= t <= g1[0]:
                        u = (t - g0[0]) / max(1e-9, g1[0] - g0[0]); return tuple(a + (b - a) * u for a, b in zip(g0[1:], g1[1:]))
            if nbad: print('  brow %d sequence %d (anim %d): %d of %d keys were thrown off the face, refilled' % (bi, si, m['seqs'][si]['aid'], nbad, len(prm)))
            newT, newR = [], []
            for t, dy, dz, tilt, bad in prm:
                if bad: dy, dz, tilt = fill(t)
                ca, sa = np.cos(tilt), np.sin(tilt)
                Y = c[1] + ca * (P[:, 1] - c[1]) - sa * (P[:, 2] - c[2]) + dy; Z = c[2] + sa * (P[:, 1] - c[1]) + ca * (P[:, 2] - c[2]) + dz
                X = np.c_[[near_x(px, y, z) + g0 for px, y, z, g0 in zip(P[:, 0], Y, Z, GAP0)], Y, Z]
                a0 = P.mean(0); b0 = X.mean(0); H = (P - a0).T @ (X - b0); U, _, Vt = np.linalg.svd(H)
                D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rm = Vt.T @ D @ U.T; tv = b0 - Rm @ a0
                got = P @ Rm.T + tv; lift = max(0.0, float((X[:, 0] - got[:, 0]).max())); tv = tv + np.array([lift, 0, 0])
                q = Matrix(Rm.tolist()).to_quaternion(); t_ = tv - piv + Rm @ piv
                newT.append((t, tuple(float(np.float32(x)) for x in t_))); newR.append((t, (float(q.x), float(q.y), float(q.z), float(q.w))))
            bn['T']['seq'][si] = newT; bn['R']['seq'][si] = newR
        bn['T']['interp'] = 1; bn['R']['interp'] = 1; bn['flags'] |= 0x200
        print('brow bone %d laid on the forehead in every sequence' % bi)
    m2io.save(m, dst); print('WROTE', dst)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
