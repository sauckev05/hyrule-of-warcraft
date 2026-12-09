# Keep Neli's hands together through the twirl's spin, on a built model.
#   python3 fix_twirl.py <in.m2> <out.m2> [anim id, default 113]
# The twirl's hands were aimed at directions fixed in the world, so as her body spun the hands (and the arm helpers that
# follow them) swung apart between turns. Through the spin her arms hold one pose relative to her chest: every key of
# both arms (each collarbone and everything under it: arm, forearm, wrist, hand, fingers, elbow and twist helpers) between
# the moment her hands meet and the moment they part is set to the pose they have when they first meet.
import bpy, sys, os, numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m2io

def samp(keys, t, d):
    if not keys: return np.array(d, float)
    if t <= keys[0][0]: return np.array(keys[0][1], float)
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0); a = np.array(a, float); b = np.array(b, float)
            if len(a) == 4:
                if a @ b < 0: b = -b
                q = a + (b - a) * u; return q / np.linalg.norm(q)
            return a + (b - a) * u
    return np.array(keys[-1][1], float)

def pose(m, si, t):
    G = []
    for bn in m['bones']:
        tt = samp(bn['T']['seq'][si], t, (0, 0, 0)); r = samp(bn['R']['seq'][si], t, (0, 0, 0, 1)); s = samp(bn['S']['seq'][si], t, (1, 1, 1))
        p = Vector(bn['pivot']); q = Quaternion((r[3], r[0], r[1], r[2]))
        M = Matrix.Translation(p + Vector(tt)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-p)
        G.append(G[bn['parent']] @ M if bn['parent'] >= 0 else M)
    return G

def main(src, dst, aid=113):
    m = m2io.load(src); B = m['bones']; V = m['verts']; P = V['p'].astype(float)
    si = [i for i, q in enumerate(m['seqs']) if q['aid'] == aid][0]
    key = {b['key']: i for i, b in enumerate(B) if b['key'] >= 0}
    clav = [B[key[0]]['parent'], B[key[1]]['parent']]                  # the collarbones above the two arm key bones
    def sub(i): out = [i]; [out.extend(sub(j)) for j, b in enumerate(B) if b['parent'] == i]; return out
    arm = sorted(set(sub(clav[0]) + sub(clav[1])))
    hand = [np.where(np.linalg.norm(P - np.array([-0.03, s_ * 0.215, 0.50]), axis=1) < 0.03)[0] for s_ in (1, -1)]
    def hand_at(G, ids):
        acc = np.zeros(3)
        for i in ids:
            v = V[i]; p = Vector(P[i]); a = Vector((0, 0, 0))
            for j, w in zip(v['j'], v['w']):
                if w: a += (G[int(j)] @ p) * (w / 255.0)
            acc += np.array(a)
        return acc / max(1, len(ids))
    times = sorted({t for b in arm for ch in 'TRS' for t, _ in B[b][ch]['seq'][si]})
    gaps = [(t, float(np.linalg.norm(hand_at(G, hand[0]) - hand_at(G, hand[1])))) for t in times for G in [pose(m, si, t)]]
    close = [t for t, g in gaps if g < 0.08]
    if not close: print('hands never meet in sequence', aid); m2io.save(m, dst); return
    t0, t1 = close[0], close[-1]; ref = {}
    for b in arm:
        for ch, dflt in (('T', (0, 0, 0)), ('R', (0, 0, 0, 1)), ('S', (1, 1, 1))): ref[(b, ch)] = samp(B[b][ch]['seq'][si], t0, dflt)
    for b in arm:
        for ch in 'TRS':
            ks = B[b][ch]['seq'][si]
            if not ks: continue
            B[b][ch]['seq'][si] = [(t, tuple(float(x) for x in ref[(b, ch)]) if t0 <= t <= t1 else v) for t, v in ks]
            if not any(t0 <= t <= t1 for t, _ in ks) and len(ks) > 1:          # keep the hold even if this bone had no key inside
                B[b][ch]['seq'][si] = sorted(ks + [(t0, tuple(ref[(b, ch)])), (t1, tuple(ref[(b, ch)]))])
    worst_before = max(g for t, g in gaps if t0 <= t <= t1)
    after = [float(np.linalg.norm(hand_at(G, hand[0]) - hand_at(G, hand[1]))) for t in range(t0, t1 + 1, 33) for G in [pose(m, si, t)]]
    print('twirl %d: hands held together %d-%d ms; hand gap was up to %.0f mm, now %.0f-%.0f mm' % (aid, t0, t1, worst_before * 1000, min(after) * 1000, max(after) * 1000))
    m2io.save(m, dst)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 113)
