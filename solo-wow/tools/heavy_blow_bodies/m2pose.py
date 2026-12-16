"""Load a neli_check dump of a creature M2 and pose/skin it (side view helpers). Local render tool only:
the dumps and the M2 files are Blizzard data and stay out of git (they live in /tmp/crx)."""
import numpy as np

def load(path):
    bones, subs, seqs = [], [], []; cur = cs = None
    for ln in open(path):
        p = ln.split()
        if not p: continue
        k = p[0]
        if k == 'B': bones.append((int(p[2]), np.array(list(map(float, p[3:6])))))
        elif k == 'S': cur = dict(V=[], I=[]); subs.append(cur)
        elif k == 'V': cur['V'].append([float(x) for x in p[1:]])
        elif k == 'I': cur['I'] = [int(x) for x in p[1:]]
        elif k == 'Q': cs = dict(aid=int(p[2]), dur=float(p[4]), T={}, R={}, C={}); seqs.append(cs)
        elif k in ('T', 'R', 'C') and cs is not None:
            ks = []
            for kv in p[2:]:
                t, v = kv.split(':'); ks.append((float(t), [float(x) for x in v.split(',')]))
            cs[k][int(p[1])] = ks
    V = np.concatenate([np.array(s['V']) for s in subs])
    offs = np.cumsum([0] + [len(s['V']) for s in subs])
    F = np.concatenate([np.array(s['I']).reshape(-1, 3) + offs[i] for i, s in enumerate(subs)])
    return dict(bones=bones, seqs=seqs, V=V, F=F)

def _samp(keys, t, d):
    if not keys: return np.array(d, float)
    if t <= keys[0][0]: return np.array(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0); a = np.array(a); b = np.array(b)
            if len(a) == 4:
                if a.dot(b) < 0: b = -b
                q = a + (b - a) * u; return q / np.linalg.norm(q)
            return a + (b - a) * u
    return np.array(keys[-1][1])

def _qm(x, y, z, w):
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def seq(m, aid, nth=0):
    return [i for i, s in enumerate(m['seqs']) if s['aid'] == aid][nth]

def pose(m, si, frac):
    s = m['seqs'][si]; t = s['dur'] * frac; G = []
    for i, (par, piv) in enumerate(m['bones']):
        tt = _samp(s['T'].get(i), t, [0, 0, 0]); r = _samp(s['R'].get(i), t, [0, 0, 0, 1]); sc = _samp(s['C'].get(i), t, [1, 1, 1])
        M = np.eye(4); M[:3, :3] = _qm(*r) @ np.diag(sc); M[:3, 3] = piv + tt - M[:3, :3] @ piv
        G.append(G[par] @ M if par >= 0 else M)
    return np.array(G)

def skin(m, G):
    V = m['V']; J = V[:, 5:9].astype(int); W = V[:, 9:13]; hv = np.c_[V[:, :3], np.ones(len(V))]
    P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j+1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    return P
